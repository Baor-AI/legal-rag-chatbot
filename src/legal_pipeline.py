"""
Pipeline RAG hỏi đáp pháp luật tiếng Việt
=========================================
  Câu hỏi → BM25 + Dense → RRF → Cross-encoder rerank → LLM → trích dẫn

Cách dùng (đường dẫn luôn tính từ thư mục gốc repo):
  python src/legal_pipeline.py                      # Chạy cả data/test_questions.json
  python src/legal_pipeline.py --chat               # Hỏi đáp trong terminal
  python src/legal_pipeline.py --ask "Câu hỏi..."   # Hỏi một câu
  python src/legal_pipeline.py --ask "..." --retrieve-only --bm25-only
                                                    # Chỉ tìm điều luật, không cần GPU/tải model
  python src/legal_pipeline.py --create-sample      # Tạo câu hỏi mẫu

Corpus tạo bằng: python src/crawler.py
"""

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
from pydantic import BaseModel
from rank_bm25 import BM25Okapi

# torch / transformers chỉ được import khi thật sự cần, để --bm25-only
# và bộ test chạy nhanh, không đòi GPU.

ROOT = Path(__file__).resolve().parent.parent

CFG = {
    "embed_model":  "intfloat/multilingual-e5-large-instruct",
    "rerank_model": "BAAI/bge-reranker-v2-m3",
    "gen_model":    "Qwen/Qwen2.5-7B-Instruct",
    "top_k_bm25":   30,
    "top_k_dense":  30,
    "rerank_candidates": 20,    # số đoạn đầu danh sách RRF đưa qua cross-encoder
    "top_k_rerank": 8,          # số ĐIỀU LUẬT (không phải số đoạn) đưa vào LLM
    "max_chunks":   12,         # trần số đoạn, để một điều rất dài không làm tràn context
    "chunk_chars":  1500,       # điều dài hơn ngưỡng này được tách theo khoản
    "max_new_tokens": 768,
    "min_score":    0.5,        # ngưỡng từ chối khi có reranker, chọn bằng evaluate_agent.py
    "corpus_path":  ROOT / "data/corpus.json",
    "test_path":    ROOT / "data/test_questions.json",
    "index_dir":    ROOT / "data/index",
    "output_path":  ROOT / "outputs/results.json",
}

EXPIRED = "Hết hiệu lực toàn bộ"


# ──────────────────────────────────────────────
#  Cấu trúc dữ liệu
# ──────────────────────────────────────────────
class Article(BaseModel):
    """Một điều luật, hoặc một phần của điều luật dài (part > 0)."""
    law_id:     str         # "04/2017/QH14"
    law_name:   str         # "Luật 04/2017/QH14 Luật Hỗ trợ doanh nghiệp nhỏ và vừa"
    article_no: str         # "Điều 4"
    content:    str
    status:     str = ""    # Tình trạng hiệu lực theo vbpl.vn
    part:       int = 0

    @property
    def article_id(self) -> str:
        """Định danh theo format nộp bài."""
        return f"{self.law_id}|{self.law_name}|{self.article_no}"

    @property
    def doc_id(self) -> str:
        return f"{self.law_id}|{self.law_name}"

    @property
    def uid(self) -> str:
        return f"{self.article_id}#{self.part}"

    @property
    def search_text(self) -> str:
        return f"{self.law_name} {self.article_no}: {self.content}"


class Question(BaseModel):
    id:       int
    question: str


class Prediction(BaseModel):
    id:                int
    question:          str
    answer:            str
    relevant_docs:     list[str]
    relevant_articles: list[str]


# ──────────────────────────────────────────────
#  1. Corpus
# ──────────────────────────────────────────────
def nfc(text: str) -> str:
    """Đưa về Unicode dựng sẵn; nếu không, "Điều" gõ tổ hợp sẽ không khớp."""
    return unicodedata.normalize("NFC", text)


def split_article(art: Article, max_chars: int) -> list[Article]:
    """
    Tách điều dài thành các phần theo ranh giới dòng (khoản/điểm), mỗi phần
    lặp lại tiêu đề điều. Không tách thì embedding/reranker (512 token) sẽ
    âm thầm bỏ qua phần cuối của điều.
    """
    if len(art.content) <= max_chars:
        return [art]

    title, _, body = art.content.partition("\n")
    if not body or len(title) > 300:
        title, body = "", art.content

    pieces: list[str] = []
    for line in body.split("\n"):
        while len(line) > max_chars:
            cut = line.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            pieces.append(line[:cut])
            line = line[cut:].lstrip()
        if line:
            pieces.append(line)

    groups, buf = [], ""
    for piece in pieces:
        if buf and len(buf) + len(piece) + 1 > max_chars:
            groups.append(buf)
            buf = piece
        else:
            buf = f"{buf}\n{piece}" if buf else piece
    if buf:
        groups.append(buf)

    return [
        art.model_copy(update={"content": f"{title}\n{g}" if title else g, "part": i})
        for i, g in enumerate(groups)
    ]


def load_corpus(path, include_expired: bool = False) -> list[Article]:
    """Đọc corpus.json: mảng {law_id, law_name, article_no, content, status?}."""
    path = Path(path)
    if not path.exists():
        raise SystemExit(f"Chưa có {path}. Hãy chạy: python src/crawler.py")

    raw = json.loads(path.read_text(encoding="utf-8"))
    articles = [
        Article(**{k: nfc(v) if isinstance(v, str) else v for k, v in item.items()})
        for item in raw
    ]
    kept = [a for a in articles if include_expired or a.status != EXPIRED]
    if not kept:
        raise SystemExit(f"{path} không có điều luật nào dùng được.")

    msg = f"[Corpus] {len(kept)} điều luật"
    if len(kept) < len(articles):
        msg += (f" (bỏ {len(articles) - len(kept)} điều của văn bản đã hết hiệu lực;"
                " thêm --include-expired để giữ)")
    print(msg)
    return kept


# ──────────────────────────────────────────────
#  2. BM25
# ──────────────────────────────────────────────
ABBREVIATIONS = {
    "dnnvv": "doanh nghiệp nhỏ và vừa",
    "sme":   "doanh nghiệp nhỏ và vừa",
    "tndn":  "thu nhập doanh nghiệp",
    "gtgt":  "giá trị gia tăng",
    "vat":   "giá trị gia tăng",
    "bhxh":  "bảo hiểm xã hội",
    "bhyt":  "bảo hiểm y tế",
    "bhtn":  "bảo hiểm thất nghiệp",
    "hđlđ":  "hợp đồng lao động",
    "nlđ":   "người lao động",
    "nsdlđ": "người sử dụng lao động",
    "tnhh":  "trách nhiệm hữu hạn",
    "đkdn":  "đăng ký doanh nghiệp",
    "shtt":  "sở hữu trí tuệ",
    "nhnn":  "ngân hàng nhà nước",
    "tctd":  "tổ chức tín dụng",
    "tktt":  "tài khoản thanh toán",
    "bhtg":  "bảo hiểm tiền gửi",
    "tsbđ":  "tài sản bảo đảm",
}


def tokenize(text: str) -> list[str]:
    """Âm tiết + bigram ("hợp_đồng"), bỏ dấu câu, mở rộng viết tắt pháp lý."""
    words = re.findall(r"\w+(?:[/\-]\w+)*", nfc(text).lower())
    words = " ".join(ABBREVIATIONS.get(w, w) for w in words).split()
    return words + [f"{a}_{b}" for a, b in zip(words, words[1:])]


def build_bm25(articles: list[Article]) -> BM25Okapi:
    return BM25Okapi([tokenize(a.search_text) for a in articles])


def search_bm25(query, bm25, articles, top_k) -> list[tuple[Article, float]]:
    scores = bm25.get_scores(tokenize(query))
    top = np.argsort(-scores, kind="stable")[:top_k]
    return [(articles[i], float(scores[i])) for i in top if scores[i] > 0]


# ──────────────────────────────────────────────
#  3. Dense retrieval
# ──────────────────────────────────────────────
def format_query(query: str, model_name: str) -> str:
    """Mỗi họ model được huấn luyện với một kiểu prompt riêng."""
    name = model_name.lower()
    if "e5" in name and "instruct" in name:
        return ("Instruct: Given a Vietnamese legal question, retrieve the law "
                f"articles that answer it\nQuery: {query}")
    return f"query: {query}" if "e5" in name else query


def format_passage(text: str, model_name: str) -> str:
    name = model_name.lower()
    return f"passage: {text}" if "e5" in name and "instruct" not in name else text


def index_fingerprint(texts: list[str], model_name: str) -> str:
    h = hashlib.sha256(model_name.encode())
    for t in texts:
        h.update(b"\0" + t.encode())
    return h.hexdigest()[:16]


def build_embeddings(articles, embed_model, model_name: str, index_dir) -> np.ndarray:
    """Cache theo nội dung corpus + tên model: đổi một trong hai là tự tính lại."""
    texts = [format_passage(a.search_text, model_name) for a in articles]
    path = Path(index_dir) / f"{index_fingerprint(texts, model_name)}.npy"
    if path.exists():
        return np.load(path)

    print(f"[Dense] Embedding {len(texts)} đoạn...")
    emb = embed_model.encode(
        texts, batch_size=16, show_progress_bar=True, normalize_embeddings=True
    ).astype("float32")
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, emb)
    return emb


def search_dense(query, embeddings, articles, embed_model, model_name, top_k):
    """Cosine trên toàn bộ vector. Với cỡ vài chục nghìn đoạn thì không cần FAISS."""
    q = embed_model.encode(
        [format_query(query, model_name)], normalize_embeddings=True
    ).astype("float32")[0]
    scores = embeddings @ q
    top = np.argsort(-scores, kind="stable")[:top_k]
    return [(articles[i], float(scores[i])) for i in top]


# ──────────────────────────────────────────────
#  4. Fusion + rerank
# ──────────────────────────────────────────────
def hybrid_fusion(*result_lists, k: int = 60) -> list[Article]:
    """Reciprocal Rank Fusion."""
    scores: dict[str, float] = {}
    by_uid: dict[str, Article] = {}
    for results in result_lists:
        for rank, (art, _) in enumerate(results):
            scores[art.uid] = scores.get(art.uid, 0) + 1 / (k + rank + 1)
            by_uid[art.uid] = art
    return [by_uid[u] for u in sorted(scores, key=scores.__getitem__, reverse=True)]


def rerank(query, candidates, reranker) -> list[tuple[Article, float]]:
    if not candidates:
        return []
    scores = reranker.predict(
        [(query, a.search_text) for a in candidates], show_progress_bar=False
    )
    order = np.argsort(-np.asarray(scores), kind="stable")
    return [(candidates[i], float(scores[i])) for i in order]


def take_articles(chunks: list[Article], top_k: int, max_chunks: int = 12) -> list[Article]:
    """Lấy các đoạn đầu bảng cho đến khi đủ top_k điều luật khác nhau."""
    seen: set[str] = set()
    out = []
    for c in chunks:
        if len(out) == max_chunks or (c.article_id not in seen and len(seen) == top_k):
            break
        seen.add(c.article_id)
        out.append(c)
    return out


class Retriever:
    def __init__(self, articles: list[Article], cfg: dict = CFG,
                 bm25_only: bool = False, use_reranker: bool = True):
        self.cfg = cfg
        self.chunks = [c for a in articles for c in split_article(a, cfg["chunk_chars"])]
        self.bm25 = build_bm25(self.chunks)
        self.embed_model = self.embeddings = self.reranker = None
        if bm25_only:
            return

        import torch
        from sentence_transformers import CrossEncoder, SentenceTransformer

        device = "cuda" if torch.cuda.is_available() else "cpu"
        self.embed_model = SentenceTransformer(cfg["embed_model"], device=device)
        self.embed_model.max_seq_length = 512
        # GTX 16xx tính fp16 chậm hơn fp32 khoảng 4 lần (đo trên GTX 1650), nên
        # việc nặng chạy fp32. Embedding câu hỏi thì ngắn, luôn fp16 cho đỡ VRAM.
        fast_half = device == "cuda" and "GTX 16" not in torch.cuda.get_device_name(0)
        if fast_half:
            self.embed_model.half()
        self.embeddings = build_embeddings(
            self.chunks, self.embed_model, cfg["embed_model"], cfg["index_dir"])
        if device == "cuda":
            self.embed_model.half()
            torch.cuda.empty_cache()
        if use_reranker:
            self.reranker = CrossEncoder(cfg["rerank_model"], device=device, max_length=512)
            if fast_half:
                self.reranker.model.half()

    def search(self, question: str, top_k: int | None = None) -> list[Article]:
        return self.search_scored(question, top_k)[0]

    def search_scored(self, question: str, top_k: int | None = None,
                      ) -> tuple[list[Article], float | None]:
        """
        Kèm điểm rerank cao nhất (0–1), dùng để biết corpus có trả lời được
        không. None khi không có reranker: điểm BM25/RRF không so được giữa
        các câu hỏi.
        """
        c = self.cfg
        lists = [search_bm25(question, self.bm25, self.chunks, c["top_k_bm25"])]
        if self.embeddings is not None:
            lists.append(search_dense(question, self.embeddings, self.chunks, self.embed_model,
                                      c["embed_model"], c["top_k_dense"]))
        ranked, best = hybrid_fusion(*lists), None
        if self.reranker is not None:
            scored = rerank(question, ranked[:c["rerank_candidates"]], self.reranker)
            ranked, best = [a for a, _ in scored], scored[0][1] if scored else 0.0
        return take_articles(ranked, top_k or c["top_k_rerank"], c["max_chunks"]), best


# ──────────────────────────────────────────────
#  5. Sinh câu trả lời
# ──────────────────────────────────────────────
SYSTEM_PROMPT = "Bạn là trợ lý pháp lý AI cho doanh nghiệp và khách hàng ngân hàng tại Việt Nam."

ANSWER_TEMPLATE = """Dựa CHÍNH XÁC vào các điều luật dưới đây, hãy trả lời câu hỏi pháp lý.

CÁC ĐIỀU LUẬT LIÊN QUAN:
{context}

CÂU HỎI: {question}

YÊU CẦU:
- Trả lời đầy đủ, rõ ràng bằng tiếng Việt
- Mỗi ý phải trích dẫn cụ thể: "theo Điều X Luật Y"
- CHỈ dùng thông tin trong các điều luật được cung cấp, chỉ trích dẫn điều thật sự liên quan
- Nếu các điều luật trên không đủ để trả lời, nói rõ là không đủ thông tin, không suy đoán
- Nếu văn bản được ghi là đã hết hiệu lực, phải nói rõ điều đó
- Kết thúc bằng câu: "Để được tư vấn chính xác, nên tham khảo luật sư."

CÂU TRẢ LỜI:"""


def build_context(chunks: list[Article]) -> str:
    """Gom các phần của cùng một điều lại, theo đúng thứ tự trong văn bản."""
    groups: dict[str, list[Article]] = {}
    for c in chunks:
        groups.setdefault(c.article_id, []).append(c)

    blocks = []
    for parts in groups.values():
        a = parts[0]
        note = " (VĂN BẢN ĐÃ HẾT HIỆU LỰC)" if a.status == EXPIRED else ""
        body = "\n[...]\n".join(p.content for p in sorted(parts, key=lambda p: p.part))
        blocks.append(f"### {a.article_no}, {a.law_name}{note}\n{body}")
    return "\n\n".join(blocks)


def build_messages(question: str, chunks: list[Article]) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": ANSWER_TEMPLATE.format(
            context=build_context(chunks), question=question)},
    ]


class RemoteGenerator:
    """LLM sau một API kiểu OpenAI: vLLM, Ollama, llama.cpp... chạy nội bộ."""

    def __init__(self, base_url: str, model: str, api_key: str = "", timeout: float = 60):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model, self.timeout = model, timeout
        self.headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}

    def chat(self, messages: list[dict], max_new_tokens: int) -> str:
        import requests

        r = requests.post(self.url, headers=self.headers, timeout=self.timeout, json={
            "model": self.model, "messages": messages,
            "max_tokens": max_new_tokens, "temperature": 0})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()

    def answer(self, question: str, chunks: list[Article], max_new_tokens: int) -> str:
        return self.chat(build_messages(question, chunks), max_new_tokens)


class Generator:
    def __init__(self, model_name: str):
        import importlib.util

        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        kwargs: dict = {"dtype": "auto"}
        if torch.cuda.is_available():
            kwargs["device_map"] = "auto"
            if importlib.util.find_spec("bitsandbytes"):
                from transformers import BitsAndBytesConfig
                # float16 vì T4 không hỗ trợ bfloat16 bằng phần cứng
                kwargs["quantization_config"] = BitsAndBytesConfig(
                    load_in_4bit=True, bnb_4bit_quant_type="nf4",
                    bnb_4bit_compute_dtype=torch.float16)
            else:
                print("[LLM] Không có bitsandbytes: nạp model không nén, cần nhiều VRAM hơn.")
        self.model = AutoModelForCausalLM.from_pretrained(model_name, **kwargs).eval()

    def answer(self, question: str, chunks: list[Article], max_new_tokens: int) -> str:
        return self.chat(build_messages(question, chunks), max_new_tokens)

    def chat(self, messages: list[dict], max_new_tokens: int) -> str:
        text = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True)
        inputs = self.tokenizer(text, return_tensors="pt").to(self.model.device)
        with self.torch.inference_mode():
            out = self.model.generate(
                **inputs, max_new_tokens=max_new_tokens, do_sample=False,
                temperature=None, top_p=None, top_k=None,
                pad_token_id=self.tokenizer.eos_token_id)
        return self.tokenizer.decode(
            out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()


# ──────────────────────────────────────────────
#  6. Trích xuất căn cứ pháp lý
# ──────────────────────────────────────────────
_NUM = r"\d+[a-zđ]?\b"
MENTION_RE = re.compile(
    rf"điều\s+({_NUM}(?:\s*(?:,|;|và|hoặc)\s*(?:điều\s+)?{_NUM})*)", re.IGNORECASE)


def _law_position(text: str, art: Article) -> int:
    """Vị trí đầu tiên mà text nhắc tới văn bản chứa art (-1 nếu không có)."""
    short_name = art.law_name.split(art.law_id, 1)[-1].strip().lower()
    hits = [text.find(k) for k in (art.law_id.lower(), short_name) if k]
    hits = [h for h in hits if h >= 0]
    return min(hits) if hits else -1


def cited_articles(answer: str, retrieved: list[Article]) -> list[Article]:
    """
    Khớp "Điều X" trong câu trả lời với các điều đã truy hồi.

    Nhiều luật cùng có "Điều 4", nên khi trùng số thì dựa vào tên/số hiệu văn
    bản đứng ngay sau (hoặc ngay trước) để chọn. Không phân biệt được thì giữ
    tất cả, vì F2 ưu tiên recall.
    """
    text = re.sub(r"\s+", " ", nfc(answer)).lower()
    arts = list({a.article_id: a for a in retrieved}.values())
    by_no: dict[str, list[Article]] = {}
    for a in arts:
        by_no.setdefault(re.sub(r"\s+", " ", a.article_no).lower(), []).append(a)

    mentions = list(MENTION_RE.finditer(text))
    cited: set[str] = set()
    for i, m in enumerate(mentions):
        prev_end = mentions[i - 1].end() if i else 0
        next_start = mentions[i + 1].start() if i + 1 < len(mentions) else len(text)
        after = text[m.end():min(next_start, m.end() + 200)]
        before = text[max(prev_end, m.start() - 200):m.start()]

        for num in re.findall(_NUM, m.group(1)):
            cands = by_no.get(f"điều {num}", [])
            if len(cands) > 1:
                for window in (after, before):
                    found = [(p, a) for a in cands if (p := _law_position(window, a)) >= 0]
                    if found:
                        pick = min if window is after else max
                        cands = [pick(found, key=lambda x: x[0])[1]]
                        break
            cited.update(a.article_id for a in cands)

    return [a for a in arts if a.article_id in cited]


LAW_ID_RE = re.compile(r"\b\d+/\d{4}/[a-zđ]+\d*(?:-[a-zđ]+)*", re.IGNORECASE)


def unsupported_mentions(answer: str, retrieved: list[Article]) -> list[str]:
    """Các "Điều X" và số hiệu văn bản trong câu trả lời mà ngữ cảnh đưa cho LLM không có."""
    def mentions(text: str) -> tuple[set[str], set[str]]:
        text = re.sub(r"\s+", " ", nfc(text)).lower()
        return ({n for m in MENTION_RE.finditer(text) for n in re.findall(_NUM, m[1])},
                set(LAW_ID_RE.findall(text)))

    known_nums, known_laws = mentions(build_context(retrieved))
    nums, laws = mentions(answer)
    return sorted(f"Điều {n}" for n in nums - known_nums) + sorted(
        x.upper() for x in laws - known_laws)


def extract_articles_from_answer(
    answer: str, retrieved: list[Article],
) -> tuple[list[str], list[str]]:
    """Theo format nộp bài; câu trả lời không trích dẫn gì thì lấy 3 điều đầu bảng."""
    matched = cited_articles(answer, retrieved) \
        or list({a.article_id: a for a in retrieved}.values())[:3]
    return sorted({a.doc_id for a in matched}), [a.article_id for a in matched]


# ──────────────────────────────────────────────
#  7. Chạy hàng loạt (có thể tiếp tục khi bị ngắt)
# ──────────────────────────────────────────────
def predict(q: Question, retriever: Retriever, generator, cfg: dict) -> Prediction:
    chunks = retriever.search(q.question)
    if generator is None:
        answer = ""
        arts = list({c.article_id: c for c in chunks}.values())
        docs, ids = sorted({a.doc_id for a in arts}), [a.article_id for a in arts]
    else:
        answer = generator.answer(q.question, chunks, cfg["max_new_tokens"])
        docs, ids = extract_articles_from_answer(answer, chunks)
    return Prediction(id=q.id, question=q.question, answer=answer,
                      relevant_docs=docs, relevant_articles=ids)


def load_partial(path: Path, run_key: str) -> dict[int, Prediction]:
    """Đọc kết quả dở dang; bỏ qua nếu thuộc cấu hình/corpus khác."""
    if not path.exists():
        return {}
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != run_key:
        return {}
    done = {}
    for line in lines[1:]:
        try:
            p = Prediction.model_validate_json(line)
        except ValueError:      # dòng cuối ghi dở khi bị ngắt
            continue
        done[p.id] = p
    return done


def run_batch(retriever: Retriever, generator, cfg: dict, run_key: str):
    from tqdm import tqdm

    test_path, out_path = Path(cfg["test_path"]), Path(cfg["output_path"])
    if not test_path.exists():
        raise SystemExit(f"Chưa có {test_path}. Tạo mẫu: "
                         "python src/legal_pipeline.py --create-sample")
    questions = [Question(**q) for q in json.loads(test_path.read_text(encoding="utf-8"))]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    partial = out_path.with_suffix(".partial.jsonl")
    done = {i: p for i, p in load_partial(partial, run_key).items()
            if any(q.id == i and q.question == p.question for q in questions)}
    if done:
        print(f"Tiếp tục lần chạy trước: đã có {len(done)}/{len(questions)} câu.")

    with open(partial, "w", encoding="utf-8") as f:
        f.write(run_key + "\n")
        for p in done.values():
            f.write(p.model_dump_json() + "\n")
        for q in tqdm(questions, desc="Inference"):
            if q.id not in done:
                done[q.id] = predict(q, retriever, generator, cfg)
                f.write(done[q.id].model_dump_json() + "\n")
                f.flush()

    out_path.write_text(
        json.dumps([done[q.id].model_dump() for q in questions],
                   ensure_ascii=False, indent=2), encoding="utf-8")
    partial.unlink()
    print(f"\n✅ Đã lưu {len(questions)} kết quả tại {out_path}")


# ──────────────────────────────────────────────
#  8. Hỏi đáp tương tác
# ──────────────────────────────────────────────
def answer_once(question: str, retriever: Retriever, generator, cfg: dict):
    chunks = retriever.search(question)
    if not chunks:
        print("Không tìm thấy điều luật liên quan.")
        return
    if generator is None:
        print("\n" + build_context(chunks))
        return
    answer = generator.answer(question, chunks, cfg["max_new_tokens"])
    status = {c.article_id: c.status for c in chunks}
    print(f"\n{answer}\n\nCăn cứ:")
    for aid in extract_articles_from_answer(answer, chunks)[1]:
        _, name, no = aid.split("|")
        note = f"  ⚠ {status[aid]}" if status[aid].startswith("Hết hiệu lực") else ""
        print(f"  - {no}, {name}{note}")


def chat(retriever: Retriever, generator, cfg: dict):
    print("\nNhập câu hỏi (Enter trống để thoát). Mỗi câu được xử lý độc lập.")
    while True:
        try:
            q = input("\n❓ ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not q:
            break
        answer_once(q, retriever, generator, cfg)


SAMPLE_QUESTIONS = [
    "Doanh nghiệp nhỏ và vừa được xác định theo tiêu chí nào?",
    "Thời hạn cấp Giấy chứng nhận đăng ký doanh nghiệp là bao lâu?",
    "Thời gian thử việc tối đa là bao lâu và lương thử việc tính thế nào?",
]


def create_sample(cfg: dict):
    path = Path(cfg["test_path"])
    if path.exists():
        raise SystemExit(f"{path} đã tồn tại, không ghi đè.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(
        [{"id": i, "question": q} for i, q in enumerate(SAMPLE_QUESTIONS, 1)],
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Đã tạo {path}")


def main(argv=None):
    # Console Windows mặc định cp1252/cp1258, in tiếng Việt sẽ lỗi
    for stream in (sys.stdout, sys.stderr, sys.stdin):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser(description="RAG hỏi đáp pháp luật Việt Nam")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--ask", metavar="CÂU_HỎI", help="Hỏi một câu rồi thoát")
    mode.add_argument("--chat", action="store_true", help="Hỏi đáp trong terminal")
    mode.add_argument("--create-sample", action="store_true", help="Tạo file câu hỏi mẫu")
    ap.add_argument("--retrieve-only", action="store_true", help="Chỉ tìm điều luật, không dùng LLM")
    ap.add_argument("--bm25-only", action="store_true", help="Không dùng embedding/reranker")
    ap.add_argument("--no-rerank", action="store_true", help="Bỏ bước cross-encoder")
    ap.add_argument("--include-expired", action="store_true",
                    help="Giữ cả văn bản đã hết hiệu lực toàn bộ")
    ap.add_argument("--embed-model", default=CFG["embed_model"])
    ap.add_argument("--gen-model", default=CFG["gen_model"])
    args = ap.parse_args(argv)

    cfg = {**CFG, "embed_model": args.embed_model, "gen_model": args.gen_model}
    if args.create_sample:
        create_sample(cfg)
        return

    articles = load_corpus(cfg["corpus_path"], args.include_expired)
    retriever = Retriever(articles, cfg, args.bm25_only, not args.no_rerank)
    generator = None if args.retrieve_only else Generator(cfg["gen_model"])

    if args.ask:
        answer_once(args.ask, retriever, generator, cfg)
    elif args.chat:
        chat(retriever, generator, cfg)
    else:
        run_key = index_fingerprint(
            [c.search_text for c in retriever.chunks],
            json.dumps([{k: str(v) for k, v in cfg.items()}, args.retrieve_only,
                        args.bm25_only, args.no_rerank, ANSWER_TEMPLATE]))
        run_batch(retriever, generator, cfg, run_key)


if __name__ == "__main__":
    main()
