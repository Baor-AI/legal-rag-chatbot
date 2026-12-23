"""
Trợ lý ngân hàng: agent LangGraph quanh pipeline RAG
====================================================
  câu hỏi → route ─┬─ loan → calculate ─┬─ (chỉ tính) → xong
                   │                    └─ (hỏi cả luật) ─┐
                   ├─ law ──────────────────→ retrieve ←──┘
                   └─ clarify                   ├─ điểm thấp → refuse
                                                └─ generate → verify

Ba nguyên tắc cho môi trường ngân hàng:
  1. Số tiền do code tính (finance.py), không do LLM.
  2. Không đủ căn cứ thì từ chối, không đoán.
  3. Trích dẫn điều luật không có trong ngữ cảnh thì bỏ câu trả lời của LLM,
     trả nguyên văn điều luật tìm được.
"""

import json
import logging
import re
import time
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from finance import LoanResult, calculate, describe, find_principal, parse_loan
from legal_pipeline import (EXPIRED, Article, build_context, cited_articles, nfc,
                            unsupported_mentions)

log = logging.getLogger("agent")

Route = Literal["law", "loan", "both"]

REFUSAL = ("Tôi không tìm thấy căn cứ trong các văn bản đang có để trả lời câu hỏi này. "
           "Bạn vui lòng hỏi lại cụ thể hơn hoặc liên hệ nhân viên ngân hàng.")
NO_INFO_RE = re.compile(r"không (có )?đủ (thông tin|căn cứ|cơ sở)", re.IGNORECASE)

# LLM nhỏ hay kẹt ở "Điều 13, Điều 13, Điều 13..."
LOOP_RE = re.compile(r"(\S.{2,80}?)(?:[\s,.;]*\1){4,}", re.DOTALL)

# Hỏi số tiền phải trả, chứ không chỉ nhắc tới khoản vay
CALC_RE = re.compile(
    r"(mỗi|hàng|một|1|từng)\s+tháng.*(bao nhiêu|mấy)|(bao nhiêu|mấy).*(mỗi|hàng|một|1)\s+tháng"
    r"|tổng (tiền )?lãi|tiền lãi.*(bao nhiêu|mấy)|(bao nhiêu|mấy).*tiền lãi"
    r"|(tính|ước tính).*(khoản vay|trả góp|tiền trả|lãi|vay)|lịch trả nợ|trả góp.*(bao nhiêu|mấy)",
    re.IGNORECASE | re.DOTALL)
LAW_RE = re.compile(
    r"\bluật|quy định|điều kiện|hợp pháp|trái phép|bị phạt|bị cấm|nghị định|thông tư|pháp lý"
    r"|thủ tục|hồ sơ|được phép|có được|trước hạn|quá hạn|tối đa|quyền|nghĩa vụ",
    re.IGNORECASE)


class State(TypedDict, total=False):
    question: str
    route: Route
    loan: LoanResult | None
    missing: list[str]
    chunks: list[Article]
    score: float | None
    draft: str
    answer: str
    cited: list[Article]
    outcome: Literal["answered", "extractive", "refused", "clarify"]
    warnings: list[str]
    timings_ms: dict[str, int]


class Citation(BaseModel):
    article_id: str
    article_no: str
    law_name:   str
    status:     str


class AgentAnswer(BaseModel):
    answer:     str
    route:      Route
    outcome:    Literal["answered", "extractive", "refused", "clarify"]
    citations:  list[Citation]
    loan:       LoanResult | None = None
    score:      float | None = None      # điểm rerank cao nhất
    warnings:   list[str] = []
    timings_ms: dict[str, int] = {}


# ──────────────────────────────────────────────
#  Chọn nhánh
# ──────────────────────────────────────────────
def route_by_rules(question: str) -> Route:
    if find_principal(question) is None or not CALC_RE.search(question):
        return "law"
    return "both" if LAW_RE.search(question) else "loan"


ROUTER_PROMPT = """Phân loại câu hỏi của khách hàng ngân hàng. Chỉ trả về JSON {{"route": "..."}} với một trong ba giá trị:
- "loan": chỉ cần tính số tiền trả góp hoặc tiền lãi của một khoản vay cụ thể
- "law": hỏi quy định, điều kiện, quyền, nghĩa vụ hoặc bất cứ điều gì khác
- "both": vừa cần tính tiền vừa hỏi quy định

Câu hỏi: {question}"""


def route_by_llm(question: str, llm) -> Route:
    """LLM trả về thứ không hợp lệ hoặc bị lỗi thì dùng luật, để dịch vụ không dừng."""
    try:
        text = llm.chat([{"role": "user", "content": ROUTER_PROMPT.format(question=question)}], 30)
        route = json.loads(re.search(r"\{.*?\}", text, re.DOTALL)[0])["route"]
        if route in ("law", "loan", "both"):
            # Không có số tiền thì không có gì để tính
            return "law" if find_principal(question) is None else route
    except Exception as e:
        log.warning("Router LLM lỗi (%s), dùng luật", type(e).__name__)
    return route_by_rules(question)


# ──────────────────────────────────────────────
#  Agent
# ──────────────────────────────────────────────
class BankingAgent:
    """
    retriever: có search_scored(question) → (chunks, score | None)
    llm:       có answer(question, chunks, max_new_tokens) và chat(...); None thì
               trả nguyên văn điều luật
    min_score: điểm rerank tối thiểu, chọn bằng evaluate_agent.py --calibrate
    """

    def __init__(self, retriever, llm=None, min_score: float = 0.0,
                 llm_router: bool = False, max_new_tokens: int = 768, show_articles: int = 3):
        self.retriever, self.llm, self.min_score = retriever, llm, min_score
        self.llm_router = llm_router and llm is not None
        self.max_new_tokens, self.show_articles = max_new_tokens, show_articles

        g = StateGraph(State)
        for node in (self.route, self.calculate, self.retrieve, self.generate,
                     self.verify, self.refuse, self.clarify, self.finish_loan):
            g.add_node(node.__name__, self._timed(node))
        g.add_edge(START, "route")
        g.add_conditional_edges("route", lambda s: "retrieve" if s["route"] == "law" else "calculate",
                                ["retrieve", "calculate"])
        g.add_conditional_edges("calculate", self._after_calculate,
                                ["clarify", "finish_loan", "retrieve"])
        g.add_conditional_edges("retrieve", self._after_retrieve, ["refuse", "generate"])
        g.add_edge("generate", "verify")
        for last in ("verify", "refuse", "clarify", "finish_loan"):
            g.add_edge(last, END)
        self.graph = g.compile()

    @staticmethod
    def _timed(node):
        def run(state: State) -> dict:
            start = time.perf_counter()
            out = node(state)
            ms = round((time.perf_counter() - start) * 1000)
            return {**out, "timings_ms": {**state.get("timings_ms", {}), node.__name__: ms}}
        return run

    # ── các nút ───────────────────────────────
    def route(self, s: State) -> dict:
        q = s["question"]
        return {"route": route_by_llm(q, self.llm) if self.llm_router else route_by_rules(q)}

    def calculate(self, s: State) -> dict:
        terms, missing = parse_loan(s["question"])
        return {"loan": calculate(terms) if terms else None, "missing": missing}

    def _after_calculate(self, s: State) -> str:
        if s["missing"]:
            return "clarify"
        return "retrieve" if s["route"] == "both" else "finish_loan"

    def retrieve(self, s: State) -> dict:
        chunks, score = self.retriever.search_scored(s["question"])
        return {"chunks": chunks, "score": score}

    def _after_retrieve(self, s: State) -> str:
        weak = s["score"] is not None and s["score"] < self.min_score
        return "refuse" if weak or not s["chunks"] else "generate"

    def generate(self, s: State) -> dict:
        if self.llm is None:
            return {"draft": ""}
        try:
            return {"draft": self.llm.answer(s["question"], s["chunks"], self.max_new_tokens)}
        except Exception as e:      # LLM hỏng thì vẫn trả được điều luật
            log.warning("LLM lỗi: %s", type(e).__name__)
            return {"draft": "", "warnings": ["Mô hình ngôn ngữ không phản hồi, trả nguyên văn điều luật."]}

    def verify(self, s: State) -> dict:
        draft, chunks = s["draft"], s["chunks"]
        warnings = list(s.get("warnings", []))
        if draft:
            invented = unsupported_mentions(draft, chunks)
            cited = cited_articles(draft, chunks)
            looping = LOOP_RE.search(draft)
            if cited and not invented and not looping:
                return self._law_answer(s, draft, cited, "answered", warnings)
            if not cited and not invented and NO_INFO_RE.search(draft):
                return self.refuse(s)
            why = ("bị lặp vô nghĩa" if looping
                   else f"trích dẫn không có trong nguồn: {', '.join(invented)}" if invented
                   else "không trích dẫn điều luật nào")
            warnings.append(f"Đã bỏ câu trả lời của mô hình vì {why}.")

        top = list(dict.fromkeys(c.article_id for c in chunks))[:self.show_articles]
        shown = [c for c in chunks if c.article_id in top]
        text = "Các điều luật liên quan nhất:\n\n" + build_context(shown)
        return self._law_answer(s, text, shown, "extractive", warnings)

    def _law_answer(self, s: State, text, cited, outcome, warnings) -> dict:
        old = sorted({c.law_name for c in cited if c.status == "Hết hiệu lực một phần"})
        if old:
            warnings = warnings + ["Văn bản đã hết hiệu lực một phần, cần đối chiếu bản sửa đổi: "
                                   + "; ".join(old)]
        if s.get("loan"):
            text = describe(s["loan"]) + "\n\n" + text
        return {"answer": text, "cited": cited, "outcome": outcome, "warnings": warnings}

    def refuse(self, s: State) -> dict:
        if s.get("loan"):       # phần tính tiền vẫn đúng, chỉ từ chối phần luật
            return {"answer": f"{describe(s['loan'])}\n\nVề quy định: {REFUSAL}",
                    "cited": [], "outcome": "answered"}
        return {"answer": REFUSAL, "cited": [], "outcome": "refused"}

    def clarify(self, s: State) -> dict:
        return {"answer": f"Để tính khoản vay, bạn cho tôi biết rõ {', '.join(s['missing'])}. "
                          "Ví dụ: vay 500 triệu, lãi suất 9%/năm, trong 20 năm.",
                "cited": [], "outcome": "clarify"}

    def finish_loan(self, s: State) -> dict:
        return {"answer": describe(s["loan"]), "cited": [], "outcome": "answered"}

    # ── gọi từ ngoài ──────────────────────────
    def ask(self, question: str) -> AgentAnswer:
        s = self.graph.invoke({"question": nfc(question).strip()})
        cited = {c.article_id: c for c in s["cited"]}.values()
        return AgentAnswer(
            answer=s["answer"], route=s["route"], outcome=s["outcome"],
            citations=[Citation(article_id=c.article_id, article_no=c.article_no,
                                law_name=c.law_name, status=c.status) for c in cited],
            loan=s.get("loan"), score=s.get("score"),
            warnings=s.get("warnings", []), timings_ms=s["timings_ms"])


__all__ = ["BankingAgent", "AgentAnswer", "route_by_rules", "route_by_llm", "REFUSAL", "EXPIRED"]
