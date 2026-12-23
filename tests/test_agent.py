import json

import pytest

pytest.importorskip("langgraph")
from fastapi.testclient import TestClient  # noqa: E402

from agent import REFUSAL, BankingAgent, route_by_llm  # noqa: E402
from api import create_app  # noqa: E402
from evaluate_agent import check_generation, check_routing, choose_threshold  # noqa: E402
from legal_pipeline import ROOT, Article  # noqa: E402

VAY = Article(law_id="39/2016/TT-NHNN", law_name="Thông tư 39/2016/TT-NHNN Cho vay",
              article_no="Điều 7", content="Điều kiện vay vốn\ntheo khoản 2 Điều 13",
              status="Hết hiệu lực một phần")
PHI = VAY.model_copy(update={"article_no": "Điều 14", "content": "Phí trả nợ trước hạn", "status": ""})
LOAN = "Vay 500 triệu lãi 9%/năm 5 năm mỗi tháng trả bao nhiêu"


class FakeRetriever:
    def __init__(self, chunks=(VAY, PHI), score=0.9):
        self.result, self.calls = (list(chunks), score), 0

    def search_scored(self, question):
        self.calls += 1
        return self.result


class FakeLLM:
    def __init__(self, reply):
        self.reply, self.calls = reply, 0

    def answer(self, *args):
        self.calls += 1
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply

    chat = answer


def agent(reply=None, min_score=0.5, **kw):
    return BankingAgent(FakeRetriever(**kw), FakeLLM(reply) if reply else None, min_score)


def test_loan_is_computed_without_search_or_llm():
    a = agent("Theo Điều 7")
    out = a.ask(LOAN)
    assert out.route == "loan" and out.loan.annuity.first_payment == 10_379_178
    assert "10.379.178 đồng" in out.answer
    assert a.retriever.calls == a.llm.calls == 0


def test_missing_terms_are_asked_for():
    out = agent().ask("Vay 500 triệu thì mỗi tháng trả bao nhiêu?")
    assert out.outcome == "clarify" and "lãi suất, thời hạn vay" in out.answer


def test_valid_answer_keeps_only_cited_articles_and_warns_on_amended_law():
    out = agent("Theo Điều 7 Thông tư 39/2016/TT-NHNN, cần đủ điều kiện.").ask("Điều kiện vay?")
    assert out.outcome == "answered"
    assert [c.article_no for c in out.citations] == ["Điều 7"]
    assert "hết hiệu lực một phần" in out.warnings[0]


def test_article_mentioned_inside_context_is_not_an_invention():
    out = agent("Theo Điều 7, dẫn chiếu Điều 13.").ask("Điều kiện vay?")
    assert out.outcome == "answered"


@pytest.mark.parametrize("reply, why", [
    ("Theo Điều 7 và Điều 99 thì được vay.", "Điều 99"),
    ("Theo Điều 7 Thông tư 99/2020/TT-NHNN thì được vay.", "99/2020/TT-NHNN"),
    ("Theo Điều 7, " + "Điều 13, " * 40, "lặp"),
    ("Bạn cứ đến ngân hàng là vay được.", "không trích dẫn"),
])
def test_ungrounded_answer_is_replaced_by_law_text(reply, why):
    out = agent(reply).ask("Điều kiện vay?")
    assert out.outcome == "extractive" and why in out.warnings[0]
    assert reply not in out.answer and "Điều kiện vay vốn" in out.answer


def test_low_score_refuses_before_calling_llm():
    a = agent("Theo Điều 7", score=0.1)
    assert a.ask("Hôm nay mưa không?").answer == REFUSAL
    assert a.llm.calls == 0


def test_model_saying_it_lacks_information_is_a_refusal():
    assert agent("Không đủ thông tin để trả lời.").ask("Điều kiện vay?").outcome == "refused"


def test_loan_part_survives_when_law_part_is_refused():
    out = agent("x", score=0.1).ask(LOAN + ", theo luật thì quá hạn bị gì?")
    assert out.route == "both" and "10.379.178 đồng" in out.answer and REFUSAL in out.answer


def test_llm_failure_degrades_to_law_text():
    out = agent(TimeoutError()).ask("Điều kiện vay?")
    assert out.outcome == "extractive" and "không phản hồi" in out.warnings[0]


def test_llm_router_falls_back_to_rules():
    assert route_by_llm(LOAN, FakeLLM('{"route": "both"}')) == "both"
    assert route_by_llm("Điều kiện vay?", FakeLLM('{"route": "loan"}')) == "law"
    for bad in ("không biết", '{"route": "xyz"}', TimeoutError()):
        assert route_by_llm(LOAN, FakeLLM(bad)) == "loan"


def test_eval_cases_do_not_regress():
    cases = json.loads((ROOT / "eval/agent_cases.json").read_text(encoding="utf-8"))["routing"]
    routed, parsed, loans = check_routing(cases)
    assert (routed, parsed) == (len(cases), loans)


def test_generation_report_counts_and_saves(tmp_path):
    gold = [{"question": "Điều kiện vay?", "relevant_articles": [VAY.article_id]},
            {"question": "Phí trả trước hạn?", "relevant_articles": [PHI.article_id]}]
    path = tmp_path / "out" / "a.json"
    got = check_generation(agent("Theo Điều 7."), gold, path)
    assert (got["answered"], got["cited_correct"], got["refused"]) == (2, 1, 0)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert [r["cited_correct"] for r in saved] == [True, False]
    assert check_generation(agent("Theo Điều 7.", score=0.1), gold)["refused"] == 2


def test_threshold_separates_two_groups():
    assert 0.2 < choose_threshold([0.8, 0.9], [0.1, 0.2]) < 0.8


# ── API ───────────────────────────────────────
def test_api():
    with TestClient(create_app(lambda: agent("Theo Điều 7."))) as c:
        assert c.get("/health").json() == {"status": "ok"}
        r = c.post("/ask", json={"question": LOAN})
        assert r.status_code == 200 and r.json()["loan"]["terms"]["months"] == 60
        assert c.post("/ask", json={"question": "a" * 1001}).status_code == 422


def test_api_hides_internal_errors():
    class Broken:
        def ask(self, q):
            raise RuntimeError("mật khẩu db là 123")
    with TestClient(create_app(lambda: Broken())) as c:
        r = c.post("/ask", json={"question": "Điều kiện vay?"})
        assert r.status_code == 500 and "123" not in r.text
