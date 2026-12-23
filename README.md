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
| Generation | `Qwen/Qwen2.5-7B-Instruct` (nén 4-bit khi có GPU) |

## Cấu trúc dự án

```
legal-rag-chatbot/
├── src/
│   ├── crawler.py            # Tải và tách điều luật → data/corpus.json
│   ├── legal_pipeline.py     # Retrieval → rerank → generation, chat trong terminal
│   └── evaluate.py           # Đo Recall@k / MRR / F2
├── eval/gold.json            # 48 câu hỏi kèm điều luật đúng
├── tests/                    # pytest, không cần GPU hay mạng
├── demo/legal-qa-demo.jsx    # Demo giao diện (React)
├── docs/ARCHITECTURE.md      # Kiến trúc & chiến lược tối ưu
├── data/                     # Corpus, câu hỏi, cache embedding (gitignored)
└── outputs/                  # results.json (gitignored)
```

## Cài đặt

Nên dùng môi trường ảo để tránh xung đột phiên bản NumPy/SciPy với các dự án khác.

```bash
git clone https://github.com/<username>/legal-rag-chatbot.git
cd legal-rag-chatbot
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## Sử dụng

**1. Tải corpus** (khoảng 30 giây, 27 văn bản, gần 2.800 điều):
```bash
python src/crawler.py             # --resume: chỉ tải phần còn thiếu; --stats: thống kê
```

Thêm văn bản khác, hoặc nạp từ file `.txt` khi nguồn không có toàn văn:
```bash
python src/crawler.py --law-id 38/2019/QH14 --name "Luật 38/2019/QH14 Luật Quản lý thuế"
python src/crawler.py --txt gtgt.txt --law-id 48/2024/QH15 --name "Luật 48/2024/QH15 Luật Thuế giá trị gia tăng"
```

**2. Hỏi đáp:**
```bash
python src/legal_pipeline.py --chat
python src/legal_pipeline.py --ask "Thời gian thử việc tối đa là bao lâu?"
```

Máy yếu, không có GPU: chỉ tra cứu điều luật, trả kết quả trong vài giây, không tải model:
```bash
python src/legal_pipeline.py --ask "Thời gian thử việc tối đa là bao lâu?" --retrieve-only --bm25-only
```

**3. Chạy hàng loạt** theo format cuộc thi (`data/test_questions.json` → `outputs/results.json`):
```bash
python src/legal_pipeline.py --create-sample    # tạo file câu hỏi mẫu nếu chưa có
python src/legal_pipeline.py                    # bị ngắt thì chạy lại, tự làm tiếp
```

**4. Đánh giá và test:**
```bash
python src/evaluate.py --bm25-only --verbose
python -m pytest
```

**5. Demo giao diện:** dán `demo/legal-qa-demo.jsx` vào một Claude Artifact. File gọi thẳng Claude API không kèm khóa nên không chạy được trong app React thông thường. Demo dùng 21 điều luật nhúng sẵn, không dùng pipeline ở trên.

## Chất lượng tìm kiếm

Đo trên `eval/gold.json`, chỉ tính văn bản còn hiệu lực:

| Cấu hình | Recall@1 | Recall@3 | Recall@8 | MRR |
|---|---|---|---|---|
| Phiên bản đầu, chỉ BM25 | 0,271 | 0,583 | 0,760 | 0,459 |
| `--bm25-only` | 0,406 | 0,708 | 0,906 | 0,602 |
| BM25 + `BAAI/bge-m3`, `--no-rerank` | 0,625 | 0,906 | 0,958 | 0,776 |

Cấu hình mặc định (E5-large-instruct + reranker) chưa được đo.

Bộ câu hỏi nhỏ, do người phát triển tự soạn và chưa được luật sư thẩm định, nên chỉ dùng để so sánh các phiên bản với nhau.

## Yêu cầu môi trường

- Python 3.10+
- Model 7B nén 4-bit cần GPU khoảng 8GB VRAM trở lên, cộng thêm embedding và reranker (Colab T4 là phù hợp). GPU nhỏ hơn có thể thử `--gen-model Qwen/Qwen2.5-1.5B-Instruct`, chất lượng sẽ thấp hơn.

## Hạn chế cần biết

- **Nội dung là bản gốc, không phải bản hợp nhất.** Điều đã bị luật khác sửa vẫn hiện nội dung cũ. Ví dụ Điều 107 Bộ luật Lao động ghi tối đa 40 giờ làm thêm/tháng, trong khi Nghị quyết 17/2022/UBTVQH15 (nguồn không có) đã nâng mức này trong một số trường hợp.
- **Thiếu toàn văn Luật Thuế GTGT 48/2024/QH15** trên nguồn. Khi chưa nạp bằng `--txt`, chatbot không đủ căn cứ để trả lời về thuế GTGT.
- Văn bản hết hiệu lực toàn bộ bị loại mặc định; dùng `--include-expired` để giữ. Trạng thái lấy từ vbpl.vn và có thể sai hoặc cũ.
- Câu trả lời của AI chỉ để tham khảo, không thay thế tư vấn pháp lý.

## Nguồn dữ liệu

[th1nhng0/vietnamese-legal-documents](https://huggingface.co/datasets/th1nhng0/vietnamese-legal-documents) (CC BY 4.0), thu thập từ [vbpl.vn](https://vbpl.vn).

## License

[MIT](./LICENSE)
