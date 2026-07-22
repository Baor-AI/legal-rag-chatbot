"""
Pipeline RAG cho cuộc thi Vietnamese Legal IR & QA
===================================================
Mô hình sử dụng (≤14B, open-source, trước 01/03/2026):
  - Embedding : intfloat/multilingual-e5-large-instruct  (560M tham số)
  - Retrieval  : BM25 (pyserini) + Dense (FAISS)  → Hybrid + Rerank
  - Generation : Qwen/Qwen2.5-7B-Instruct  (7B tham số)

Cài đặt:
  pip install torch transformers sentence-transformers faiss-cpu
  pip install rank_bm25 pyserini underthesea pydantic tqdm

Cấu trúc thư mục:
  data/
    corpus.json          ← Điều luật (do bạn thu thập)
    test_questions.json  ← File câu hỏi cuộc thi
  outputs/
    results.json         ← Kết quả nộp bài
"""

import json
import os
import re
import time
from pathlib import Path

import faiss
import numpy as np
import torch
from pydantic import BaseModel
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer, CrossEncoder
from tqdm import tqdm
from transformers import AutoModelForCausalLM, AutoTokenizer

# ──────────────────────────────────────────────
#  Cấu hình
# ──────────────────────────────────────────────
CFG = {
    "embed_model": "intfloat/multilingual-e5-large-instruct",
    "gen_model":   "Qwen/Qwen2.5-7B-Instruct",
    "rerank_model": "BAAI/bge-reranker-v2-m3",      # cross-encoder
    "top_k_bm25":   20,
    "top_k_dense":  20,
    "top_k_rerank":  8,
    "max_new_tokens": 512,
    "corpus_path":  "data/corpus.json",
    "test_path":    "data/test_questions.json",
    "output_path":  "outputs/results.json",
    "device":       "cuda" if torch.cuda.is_available() else "cpu",
}


# ──────────────────────────────────────────────
#  Cấu trúc dữ liệu
# ──────────────────────────────────────────────
class Article(BaseModel):
    law_id:      str    # "04/2017/QH14"
    law_name:    str    # "Luật 04/2017/QH14 Luật Hỗ trợ doanh nghiệp nhỏ và vừa"
    article_no:  str    # "Điều 4"
    content:     str    # Nội dung điều luật
    chunk_id:    str    # "{law_id}|{law_name}|{article_no}" — dùng để format kết quả

class Question(BaseModel):
    id:       int
    question: str

class Prediction(BaseModel):
    id:               int
    question:         str
    answer:           str
    relevant_docs:    list[str]
    relevant_articles: list[str]


# ──────────────────────────────────────────────
#  1. Tải & chuẩn bị corpus
# ──────────────────────────────────────────────
def load_corpus(path: str) -> list[Article]:
    """
    corpus.json — mảng các object:
    [
      {
        "law_id": "04/2017/QH14",
        "law_name": "Luật 04/2017/QH14 Luật Hỗ trợ doanh nghiệp nhỏ và vừa",
        "article_no": "Điều 4",
        "content": "Tiêu chí xác định DNNVV..."
      },
      ...
    ]
    """
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)

    articles = []
    for item in raw:
        chunk_id = f"{item['law_id']}|{item['law_name']}|{item['article_no']}"
        articles.append(Article(chunk_id=chunk_id, **item))
    print(f"[Corpus] Đã tải {len(articles)} điều luật từ {path}")
    return articles


# ──────────────────────────────────────────────
#  2. BM25 index
# ──────────────────────────────────────────────
def build_bm25(articles: list[Article]) -> BM25Okapi:
    """Tokenize tiếng Việt bằng ký tự + từ (đơn giản, không cần underthesea)."""
    tokenized = [
        (art.article_no + " " + art.content).lower().split()
        for art in articles
    ]
    bm25 = BM25Okapi(tokenized)
    print("[BM25] Index đã xây dựng xong.")
    return bm25


def search_bm25(
    query: str,
    bm25: BM25Okapi,
    articles: list[Article],
    top_k: int,
) -> list[tuple[Article, float]]:
    tokens = query.lower().split()
    scores = bm25.get_scores(tokens)
    top_idx = np.argsort(scores)[::-1][:top_k]
    return [(articles[i], float(scores[i])) for i in top_idx]


# ──────────────────────────────────────────────
#  3. Dense retrieval (Sentence-Transformers + FAISS)
# ──────────────────────────────────────────────
def build_faiss(
    articles: list[Article],
    embed_model: SentenceTransformer,
    index_path: str = "faiss.index",
) -> faiss.IndexFlatIP:
    if os.path.exists(index_path):
        print(f"[FAISS] Tải index từ {index_path}")
        index = faiss.read_index(index_path)
        return index

    texts = [
        f"passage: {art.law_name} {art.article_no}: {art.content}"
        for art in articles
    ]
    print(f"[FAISS] Embedding {len(texts)} điều luật...")
    embeddings = embed_model.encode(
        texts, batch_size=32, show_progress_bar=True,
        normalize_embeddings=True,
    ).astype("float32")

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)   # Inner product = cosine trên vector đã normalize
    index.add(embeddings)
    faiss.write_index(index, index_path)
    print(f"[FAISS] Index đã lưu tại {index_path}")
    return index


def search_dense(
    query: str,
    index: faiss.IndexFlatIP,
    articles: list[Article],
    embed_model: SentenceTransformer,
    top_k: int,
) -> list[tuple[Article, float]]:
    q_emb = embed_model.encode(
        [f"query: {query}"],
        normalize_embeddings=True,
    ).astype("float32")
    scores, idxs = index.search(q_emb, top_k)
    results = [(articles[i], float(scores[0][j])) for j, i in enumerate(idxs[0])]
    return results


# ──────────────────────────────────────────────
#  4. Hybrid fusion + Rerank
# ──────────────────────────────────────────────
def hybrid_fusion(
    bm25_results: list[tuple[Article, float]],
    dense_results: list[tuple[Article, float]],
    k: int = 60,
) -> list[Article]:
    """Reciprocal Rank Fusion."""
    scores: dict[str, float] = {}
    for rank, (art, _) in enumerate(bm25_results):
        scores[art.chunk_id] = scores.get(art.chunk_id, 0) + 1 / (k + rank + 1)
    for rank, (art, _) in enumerate(dense_results):
        scores[art.chunk_id] = scores.get(art.chunk_id, 0) + 1 / (k + rank + 1)

    art_map = {art.chunk_id: art for art, _ in bm25_results + dense_results}
    sorted_ids = sorted(scores, key=scores.__getitem__, reverse=True)
    return [art_map[cid] for cid in sorted_ids]


def rerank(
    query: str,
    candidates: list[Article],
    reranker: CrossEncoder,
    top_k: int,
) -> list[Article]:
    pairs = [
        (query, f"{art.law_name} {art.article_no}: {art.content}")
        for art in candidates
    ]
    scores = reranker.predict(pairs, show_progress_bar=False)
    ranked = sorted(zip(scores, candidates), key=lambda x: x[0], reverse=True)
    return [art for _, art in ranked[:top_k]]


# ──────────────────────────────────────────────
#  5. Answer generation (Qwen2.5-7B-Instruct)
# ──────────────────────────────────────────────
ANSWER_TEMPLATE = """Bạn là chuyên gia pháp lý AI cho doanh nghiệp SME Việt Nam.
Dựa CHÍNH XÁC vào các điều luật được cung cấp dưới đây, hãy trả lời câu hỏi pháp lý.

CÁC ĐIỀU LUẬT LIÊN QUAN:
{context}

CÂU HỎI: {question}

YÊU CẦU:
- Trả lời đầy đủ, rõ ràng bằng tiếng Việt
- Trích dẫn cụ thể: "theo Điều X [Tên luật]..."
- CHỈ dùng thông tin trong các điều luật được cung cấp
- Nêu rõ nếu thông tin không đủ để trả lời đầy đủ
- Cuối câu trả lời nhắc nhở: "Để được tư vấn chính xác, nên tham khảo luật sư."

CÂU TRẢ LỜI:"""


def build_context(articles: list[Article]) -> str:
    lines = []
    for art in articles:
        lines.append(
            f"[{art.law_id}] {art.law_name} — {art.article_no}:\n{art.content}"
        )
    return "\n\n".join(lines)


def generate_answer(
    question: str,
    retrieved: list[Article],
    tokenizer,
    gen_model,
    max_new_tokens: int = 512,
) -> str:
    context = build_context(retrieved)
    prompt = ANSWER_TEMPLATE.format(context=context, question=question)

    messages = [
        {"role": "system", "content": "Bạn là trợ lý pháp lý AI chuyên nghiệp cho doanh nghiệp Việt Nam."},
        {"role": "user",   "content": prompt},
    ]
    text = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    device = "cuda" if torch.cuda.is_available() else "cpu"
    inputs = tokenizer(text, return_tensors="pt").to(device)

    with torch.no_grad():
        out = gen_model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            temperature=1.0,
            pad_token_id=tokenizer.eos_token_id,
        )
    answer = tokenizer.decode(
        out[0][inputs.input_ids.shape[1]:], skip_special_tokens=True
    ).strip()
    return answer


# ──────────────────────────────────────────────
#  6. Trích xuất căn cứ pháp lý từ câu trả lời
# ──────────────────────────────────────────────
def extract_articles_from_answer(
    answer: str,
    retrieved: list[Article],
) -> tuple[list[str], list[str]]:
    """
    Tìm "Điều X" trong câu trả lời → match với retrieved articles.
    Format output: "<law_id>|<law_name>|<Điều X>"
    """
    mentioned = set(re.findall(r"Điều\s+\d+[a-zđ]?", answer))

    matched_articles: list[str] = []
    matched_doc_ids:  set[str]  = set()

    for art in retrieved:
        art_no_norm = re.sub(r"\s+", " ", art.article_no.strip())
        for m in mentioned:
            m_norm = re.sub(r"\s+", " ", m.strip())
            if art_no_norm == m_norm:
                matched_articles.append(art.chunk_id)   # "law_id|law_name|Điều X"
                matched_doc_ids.add(f"{art.law_id}|{art.law_name}")
                break

    # Nếu trích xuất từ câu trả lời không có → fallback lấy top retrieved
    if not matched_articles:
        for art in retrieved[:3]:
            matched_articles.append(art.chunk_id)
            matched_doc_ids.add(f"{art.law_id}|{art.law_name}")

    return sorted(matched_doc_ids), matched_articles


# ──────────────────────────────────────────────
#  7. Pipeline chính
# ──────────────────────────────────────────────
def run_pipeline():
    Path("outputs").mkdir(exist_ok=True)

    # --- Load models ---
    print("\n[1/5] Tải mô hình embedding...")
    embed_model = SentenceTransformer(CFG["embed_model"], device=CFG["device"])

    print("[2/5] Tải mô hình cross-encoder (reranker)...")
    reranker = CrossEncoder(CFG["rerank_model"], device=CFG["device"], max_length=512)

    print("[3/5] Tải mô hình sinh câu trả lời (Qwen2.5-7B)...")
    tokenizer = AutoTokenizer.from_pretrained(CFG["gen_model"])
    gen_model = AutoModelForCausalLM.from_pretrained(
        CFG["gen_model"],
        torch_dtype=torch.bfloat16,
        device_map="auto",
    )
    gen_model.eval()

    # --- Load & index corpus ---
    print("[4/5] Xây dựng index...")
    articles = load_corpus(CFG["corpus_path"])
    bm25     = build_bm25(articles)
    faiss_idx = build_faiss(articles, embed_model)

    # --- Load test questions ---
    with open(CFG["test_path"], encoding="utf-8") as f:
        raw_qs = json.load(f)
    questions = [Question(**q) for q in raw_qs]
    print(f"[5/5] Xử lý {len(questions)} câu hỏi...\n")

    # --- Inference loop ---
    predictions: list[Prediction] = []

    for q in tqdm(questions, desc="Inference"):
        # Retrieval
        bm25_res  = search_bm25(q.question, bm25, articles, CFG["top_k_bm25"])
        dense_res = search_dense(q.question, faiss_idx, articles, embed_model, CFG["top_k_dense"])
        fused     = hybrid_fusion(bm25_res, dense_res)
        reranked  = rerank(q.question, fused, reranker, CFG["top_k_rerank"])

        # Generation
        answer = generate_answer(
            q.question, reranked, tokenizer, gen_model, CFG["max_new_tokens"]
        )

        # Extract citations
        rel_docs, rel_arts = extract_articles_from_answer(answer, reranked)

        predictions.append(Prediction(
            id=q.id,
            question=q.question,
            answer=answer,
            relevant_docs=rel_docs,
            relevant_articles=rel_arts,
        ))

    # --- Lưu kết quả ---
    output = [p.model_dump() for p in predictions]
    with open(CFG["output_path"], "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Đã lưu {len(predictions)} câu trả lời tại {CFG['output_path']}")
    print("   Nén file: zip submission.zip results.json")
    print("   Nộp bài:  http://leaderboard.aiguru.com.vn/")


# ──────────────────────────────────────────────
#  8. Script thu thập corpus (ví dụ)
# ──────────────────────────────────────────────
CORPUS_EXAMPLE = [
    {
        "law_id":    "04/2017/QH14",
        "law_name":  "Luật 04/2017/QH14 Luật Hỗ trợ doanh nghiệp nhỏ và vừa",
        "article_no":"Điều 4",
        "content":   "Tiêu chí xác định DNNVV: Số lao động tham gia BHXH bình quân năm không quá 200 người VÀ đáp ứng một trong hai tiêu chí: tổng nguồn vốn không quá 100 tỷ đồng HOẶC tổng doanh thu của năm trước không quá 300 tỷ đồng."
    },
    {
        "law_id":    "04/2017/QH14",
        "law_name":  "Luật 04/2017/QH14 Luật Hỗ trợ doanh nghiệp nhỏ và vừa",
        "article_no":"Điều 5",
        "content":   "Điều kiện được hỗ trợ: (1) Thành lập, hoạt động theo pháp luật doanh nghiệp; (2) Đáp ứng tiêu chí DNNVV tại Điều 4; (3) Không có nợ thuế quá hạn trên 6 tháng; (4) Đáp ứng điều kiện cụ thể từng nội dung hỗ trợ."
    },
    # Thêm nhiều điều luật tại đây...
]


def create_sample_corpus():
    """Tạo corpus mẫu để kiểm tra pipeline."""
    Path("data").mkdir(exist_ok=True)
    with open("data/corpus.json", "w", encoding="utf-8") as f:
        json.dump(CORPUS_EXAMPLE, f, ensure_ascii=False, indent=2)
    print("Đã tạo data/corpus.json mẫu.")

    sample_questions = [
        {"id": 1, "question": "Doanh nghiệp nhỏ và vừa phải đáp ứng điều kiện nào để được hỗ trợ theo Luật Hỗ trợ doanh nghiệp nhỏ và vừa?"}
    ]
    with open("data/test_questions.json", "w", encoding="utf-8") as f:
        json.dump(sample_questions, f, ensure_ascii=False, indent=2)
    print("Đã tạo data/test_questions.json mẫu.")


# ──────────────────────────────────────────────
#  Nguồn dữ liệu gợi ý
# ──────────────────────────────────────────────
DATA_SOURCES = """
NGUỒN DỮ LIỆU GỢI Ý (thu thập corpus):
  1. https://vbpl.vn                   ← Cơ sở pháp luật quốc gia (chính thống)
  2. https://thuvienphapluat.vn        ← Thư viện pháp luật (cần đăng ký)
  3. https://luatvietnam.vn            ← Luật Việt Nam
  4. https://congbao.chinhphu.vn       ← Công báo Chính phủ

CÁC VĂN BẢN QUAN TRỌNG CẦN THU THẬP:
  - Luật Doanh nghiệp 2020 (59/2020/QH14)
  - Luật Hỗ trợ DNNVV 2017 (04/2017/QH14) + Nghị định 80/2021/NĐ-CP
  - Bộ Luật Lao động 2019 (45/2019/QH14) + Nghị định 145/2020/NĐ-CP
  - Luật Thuế TNDN (14/2008/QH12) + sửa đổi
  - Luật Thuế GTGT (13/2008/QH12) + sửa đổi
  - Luật Kế toán 2015 (88/2015/QH13)
  - Luật Đầu tư 2020 (61/2020/QH14)
  - Luật Thương mại 2005 (36/2005/QH11)
  - Bộ Luật Dân sự 2015 (91/2015/QH13) — phần hợp đồng
"""


if __name__ == "__main__":
    import sys
    if "--create-sample" in sys.argv:
        create_sample_corpus()
        print(DATA_SOURCES)
    else:
        run_pipeline()
