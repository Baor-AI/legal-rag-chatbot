# ⚖️ Vietnamese Legal RAG Chatbot

Chatbot hỏi–đáp pháp luật tiếng Việt, dùng kiến trúc **RAG (Retrieval-Augmented Generation)**: tìm điều luật liên quan trước, rồi đưa cho LLM sinh câu trả lời có trích dẫn nguồn. Xây dựng cho cuộc thi Vietnamese Legal IR & QA (VLSP2025).

## Kiến trúc

```
Câu hỏi
  → Retrieval (BM25 + Dense Embedding, Reciprocal Rank Fusion)
  → Rerank (Cross-Encoder)
  → Generation (Qwen2.5-7B-Instruct)
  → Câu trả lời + trích dẫn "Điều X"
```

Chi tiết đầy đủ (mô hình dùng, chiến lược tối ưu điểm F2, format nộp bài): [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md).

| Thành phần | Mô hình |
|---|---|
| Embedding | `intfloat/multilingual-e5-large-instruct` |
| Reranker | `BAAI/bge-reranker-v2-m3` |
| Generation | `Qwen/Qwen2.5-7B-Instruct` (4-bit quantized) |

## Cấu trúc dự án

```
legal-rag-chatbot/
├── src/
│   ├── crawler.py           # Thu thập văn bản pháp luật (vbpl.vn / HuggingFace corpus)
│   └── legal_pipeline.py     # Pipeline retrieval → rerank → generation
├── demo/
│   └── legal-qa-demo.jsx     # Demo giao diện hỏi–đáp (React)
├── docs/
│   └── ARCHITECTURE.md       # Kiến trúc & chiến lược tối ưu
├── data/                      # Corpus, câu hỏi test (gitignored, tự tạo lại)
├── outputs/                   # results.json (gitignored, tự sinh ra)
├── requirements.txt
├── LICENSE
└── .gitignore
```

## Cài đặt

```bash
git clone https://github.com/<username>/legal-rag-chatbot.git
cd legal-rag-chatbot
pip install -r requirements.txt
```

## Sử dụng

**1. Thu thập corpus** (chạy từ thư mục gốc repo):
```bash
python src/crawler.py --resume
```

Các cờ khác của crawler:
```bash
python src/crawler.py --check      # Kiểm tra kết nối, không crawl
python src/crawler.py --stats      # Xem thống kê corpus hiện có
```

**2. Chạy pipeline:**
```bash
python src/legal_pipeline.py
```

Kết quả xuất ra `outputs/results.json`, gồm `id`, `question`, `answer`, `relevant_docs`, `relevant_articles` — đúng format nộp bài cuộc thi.

**3. Xem demo giao diện:** mở `demo/legal-qa-demo.jsx` trong môi trường React (hoặc dán vào một component sẵn có).

## Yêu cầu môi trường

- Python 3.10+
- Khuyến khích GPU (Colab T4 trở lên) để chạy `legal_pipeline.py` — dùng CPU sẽ rất chậm với model 7B.

## Ghi chú

- `data/` và `outputs/` không nằm trong repo (quá lớn / dễ sinh lại) — chỉ giữ `.gitkeep` để giữ cấu trúc thư mục.
- Model weights tải tự động qua HuggingFace khi chạy lần đầu, không lưu trong repo.

## License

[MIT](./LICENSE)
