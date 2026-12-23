# ⚖️ Trợ lý ngân hàng & pháp luật tiếng Việt

Agent hỏi–đáp về quy định ngân hàng và pháp luật doanh nghiệp: tra điều luật, tính khoản vay, trả lời có trích dẫn, và **từ chối khi không đủ căn cứ**. Phần tìm kiếm ban đầu xây cho cuộc thi Vietnamese Legal IR & QA (VLSP2025).

## Kiến trúc

```
Câu hỏi → Router ─┬─ tính khoản vay → code đọc số và tính (không dùng LLM)
                  ├─ hỏi luật ──────→ BM25 + Dense → RRF → Rerank
                  │                     ├─ điểm thấp → từ chối
                  │                     └─ LLM trả lời → kiểm tra trích dẫn
                  └─ thiếu thông tin → hỏi lại
```

- **Tiền do code tính:** thông số mơ hồ (hai mức lãi, hai thời hạn) thì hỏi lại, không đoán.
- **Kiểm tra trích dẫn:** câu trả lời không trích dẫn, hoặc nhắc tới "Điều X" không có trong ngữ cảnh, bị thay bằng nguyên văn điều luật.
- **LLM hỏng vẫn phục vụ được:** hết thời gian chờ thì trả nguyên văn điều luật.
- **Log không ghi nội dung câu hỏi**, vì có thể chứa thông tin khách hàng.

Chi tiết đầy đủ (mô hình dùng, chiến lược tối ưu điểm F2, format nộp bài): [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md).

| Thành phần | Mô hình |
|---|---|
| Agent, API | LangGraph, FastAPI |
| Embedding | `BAAI/bge-m3` (API) hoặc `intfloat/multilingual-e5-large-instruct` |
| Reranker | `BAAI/bge-reranker-v2-m3` |
| Generation | `Qwen/Qwen2.5-7B-Instruct`, hoặc LLM bất kỳ sau API kiểu OpenAI (vLLM, Ollama) |

## Cấu trúc dự án

```
legal-rag-chatbot/
├── src/
│   ├── crawler.py            # Tải và tách điều luật → data/corpus.json
│   ├── legal_pipeline.py     # Retrieval → rerank → generation, chat trong terminal
│   ├── finance.py            # Đọc thông số khoản vay, tính lịch trả nợ
│   ├── agent.py              # Agent LangGraph
│   ├── api.py                # REST API
│   ├── evaluate.py           # Đo Recall@k / MRR / F2, so các cấu hình
│   └── evaluate_agent.py     # Đo router, ngưỡng từ chối, trích dẫn của LLM
├── eval/
│   ├── gold.json             # 48 câu về doanh nghiệp, lao động, thuế
│   ├── banking_gold.json     # 36 câu về ngân hàng
│   └── agent_cases.json      # Câu thử router và câu ngoài phạm vi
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

**1. Tải corpus** (43 văn bản, khoảng 3.470 điều):
```bash
python src/crawler.py             # --resume: chỉ tải phần còn thiếu; --stats: thống kê
```

Thêm văn bản khác, hoặc nạp từ file `.txt` khi nguồn không có toàn văn:
```bash
python src/crawler.py --law-id 38/2019/QH14 --name "Luật 38/2019/QH14 Luật Quản lý thuế"
python src/crawler.py --txt gtgt.txt --law-id 48/2024/QH15 --name "Luật 48/2024/QH15 Luật Thuế giá trị gia tăng"
```

**2. Chạy API** (tài liệu tại http://localhost:8000/docs):
```bash
docker compose up --build                       # chế độ BM25, không cần GPU
```
```bash
curl localhost:8000/ask -H "Content-Type: application/json" \
  -d '{"question": "Vay 500 triệu lãi 9%/năm 20 năm, mỗi tháng trả bao nhiêu?"}'
```
Thêm LLM: đặt `LLM_BASE_URL` và `LLM_MODEL`. Với Ollama phải đặt `OLLAMA_CONTEXT_LENGTH=8192`; để mặc định thì ngữ cảnh dài có thể bị cắt.

Tìm kiếm đầy đủ (cần `requirements.txt` và GPU):
```bash
RAG_MODE=hybrid uvicorn api:app --app-dir src
```

**3. Hỏi đáp trong terminal:**
```bash
python src/legal_pipeline.py --chat
python src/legal_pipeline.py --ask "Thời gian thử việc tối đa là bao lâu?"
```

Máy yếu, không có GPU: chỉ tra cứu điều luật, trả kết quả trong vài giây, không tải model:
```bash
python src/legal_pipeline.py --ask "Thời gian thử việc tối đa là bao lâu?" --retrieve-only --bm25-only
```

**4. Chạy hàng loạt** theo format cuộc thi (`data/test_questions.json` → `outputs/results.json`):
```bash
python src/legal_pipeline.py --create-sample    # tạo file câu hỏi mẫu nếu chưa có
python src/legal_pipeline.py                    # bị ngắt thì chạy lại, tự làm tiếp
```

**5. Đánh giá và test:**
```bash
python src/evaluate.py --bm25-only --verbose
python src/evaluate.py --ablation --embed-model BAAI/bge-m3 --gold eval/banking_gold.json
python src/evaluate_agent.py --refusal
python -m pytest
```

**6. Demo giao diện:** dán `demo/legal-qa-demo.jsx` vào một Claude Artifact. File gọi thẳng Claude API không kèm khóa nên không chạy được trong app React thông thường. Demo dùng 21 điều luật nhúng sẵn, không dùng pipeline ở trên.

## Kết quả đo

**Tìm kiếm** trên 3.160 điều còn hiệu lực, dùng `BAAI/bge-m3` và `BAAI/bge-reranker-v2-m3`:

| Cấu hình | Ngân hàng (36 câu): Recall@1 | Recall@8 | MRR | Doanh nghiệp (48 câu): Recall@1 | Recall@8 | MRR |
|---|---|---|---|---|---|---|
| BM25 | 0,431 | 0,722 | 0,586 | 0,406 | 0,885 | 0,591 |
| BM25 + dense | 0,514 | 0,903 | 0,693 | 0,625 | 0,958 | 0,773 |
| BM25 + dense + rerank | **0,792** | **0,972** | **0,910** | **0,823** | **1,000** | **0,913** |

**Từ chối câu ngoài phạm vi:** ngưỡng 0,5 chọn trên 48 câu doanh nghiệp + 20 câu ngoài phạm vi, kiểm tra trên 36 câu ngân hàng + 20 câu ngoài phạm vi khác.

| | Từ chối đúng câu ngoài phạm vi | Giữ lại câu trả lời được |
|---|---|---|
| Tập chọn ngưỡng | 100% | 95,8% |
| Tập kiểm tra | 95% | 83,3% |

Ngưỡng nghiêng về an toàn: 6/36 câu ngân hàng bị từ chối nhầm, chủ yếu là câu hỏi đời thường khác xa lời văn luật. Hạ `MIN_SCORE` nếu muốn trả lời nhiều hơn.

**LLM trả lời** 36 câu ngân hàng, tìm kiếm đầy đủ, cùng điều kiện trên Colab T4 (`notebooks/evaluate_qwen_7b.ipynb`):

| Model (Ollama) | Được trả lời | Trích trúng điều đúng | Bị bước kiểm tra chặn | Từ chối do điểm thấp |
|---|---|---|---|---|
| `qwen2.5:1.5b` | 27 | 18/27 (67%) | 3 | 6 |
| `qwen2.5:7b` | 30 | **29/30 (97%)** | 0 | 6 |

"Trích trúng" nghĩa là có ít nhất một điều đúng trong các điều được trích, **không có nghĩa là nội dung đúng**. Đọc sơ bộ 30 câu của bản 7B và đối chiếu với luật, có 5 câu sai rõ dù trích trúng điều:

- Giới hạn cho vay một khách hàng: lấy mức 15% của tổ chức tín dụng phi ngân hàng thay cho mức của ngân hàng thương mại (13% trong năm 2026).
- Mang tiền mặt qua cửa khẩu: áp mức 400 triệu đồng của kim khí quý, đá quý cho tiền mặt.
- Phí trả nợ trước hạn, thu hồi nợ trước hạn: nói luật không quy định, trong khi điều được trích có quy định.
- Giấy tờ vay vốn: lẫn hồ sơ khách hàng nộp với hồ sơ ngân hàng lưu giữ.

Vì vậy câu trả lời của LLM vẫn cần người kiểm tra, nhất là các con số. Để trống `LLM_BASE_URL` thì API trả nguyên văn điều luật.

**Tốc độ** trên GTX 1650 4GB: rerank 20 đoạn mất khoảng 4,5 giây mỗi câu; chế độ BM25 dưới 0,1 giây. Dòng GTX 16xx tính fp16 chậm hơn fp32 khoảng 4 lần nên code tự chuyển reranker sang fp32.

Bộ câu hỏi nhỏ, do người phát triển tự soạn và chưa được luật sư thẩm định, nên chỉ dùng để so sánh các cấu hình với nhau.

## Yêu cầu môi trường

- Python 3.10+
- Model 7B nén 4-bit cần GPU khoảng 8GB VRAM trở lên, cộng thêm embedding và reranker (Colab T4 là phù hợp). GPU nhỏ hơn có thể thử `--gen-model Qwen/Qwen2.5-1.5B-Instruct`, chất lượng sẽ thấp hơn.

## Hạn chế cần biết

- **Nội dung là bản gốc, không phải bản hợp nhất.** Điều đã bị luật khác sửa vẫn hiện nội dung cũ. Ví dụ Điều 107 Bộ luật Lao động ghi tối đa 40 giờ làm thêm/tháng, trong khi Nghị quyết 17/2022/UBTVQH15 (nguồn không có) đã nâng mức này trong một số trường hợp.
- **Thiếu toàn văn Luật Thuế GTGT 48/2024/QH15** trên nguồn. Khi chưa nạp bằng `--txt`, chatbot không đủ căn cứ để trả lời về thuế GTGT.
- Bước kiểm tra trích dẫn chặn được điều luật bịa, chưa phát hiện được việc diễn giải sai một điều có thật.
- API chưa có xác thực và giới hạn tần suất; cần đặt sau API gateway.
- Văn bản hết hiệu lực toàn bộ bị loại mặc định; dùng `--include-expired` để giữ. Trạng thái lấy từ vbpl.vn và có thể sai hoặc cũ.
- Câu trả lời của AI chỉ để tham khảo, không thay thế tư vấn pháp lý.

## Nguồn dữ liệu

[th1nhng0/vietnamese-legal-documents](https://huggingface.co/datasets/th1nhng0/vietnamese-legal-documents) (CC BY 4.0), thu thập từ [vbpl.vn](https://vbpl.vn).

## License

[MIT](./LICENSE)
