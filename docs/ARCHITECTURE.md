# Giải Pháp: Vietnamese Legal IR & QA Competition

## Kiến Trúc Tổng Quan

```
Câu hỏi pháp lý
      │
      ▼
┌─────────────────────────────────────────┐
│         RETRIEVAL LAYER                 │
│  ┌──────────────┐  ┌─────────────────┐  │
│  │  BM25 (từ)   │  │  Dense Embed    │  │
│  │ rank_bm25    │  │  (E5-large)     │  │
│  └──────┬───────┘  └────────┬────────┘  │
│         │  Reciprocal       │           │
│         └─── Rank Fusion ───┘           │
│                  │                      │
│         ┌────────▼────────┐             │
│         │  Cross-Encoder  │             │
│         │  Reranker (BGE) │             │
│         └────────┬────────┘             │
└──────────────────┼──────────────────────┘
                   │ Top-8 điều luật
                   ▼
┌─────────────────────────────────────────┐
│         GENERATION LAYER                │
│  System prompt + Điều luật + Câu hỏi   │
│           ↓                             │
│    Qwen2.5-7B-Instruct                  │
│           ↓                             │
│    Câu trả lời tiếng Việt              │
│           ↓                             │
│    Trích xuất "Điều X" → relevant_*    │
└─────────────────────────────────────────┘
                   │
                   ▼
            results.json
```

---

## Mô Hình Được Phép Dùng (≤14B, trước 01/03/2026)

### Embedding (Retrieval)
| Mô hình | Kích thước | Ưu điểm |
|---------|-----------|---------|
| `intfloat/multilingual-e5-large-instruct` | 560M | Tốt nhất cho đa ngôn ngữ |
| `BAAI/bge-m3` | 570M | Hybrid BM25+Dense tích hợp sẵn |
| `dangvantuan/vietnamese-embedding` | 120M | Tiếng Việt chuyên biệt |

### Reranker (Cross-Encoder)
| Mô hình | Ưu điểm |
|---------|---------|
| `BAAI/bge-reranker-v2-m3` | Đa ngôn ngữ, mạnh nhất |
| `cross-encoder/ms-marco-MiniLM-L-12-v2` | Nhẹ, nhanh |

### Generation (≤14B tham số)
| Mô hình | Kích thước | Tiếng Việt |
|---------|-----------|-----------|
| `Qwen/Qwen2.5-7B-Instruct` | 7B | ⭐⭐⭐⭐ Tốt nhất |
| `meta-llama/Llama-3.1-8B-Instruct` | 8B | ⭐⭐⭐ |
| `google/gemma-2-9b-it` | 9B | ⭐⭐⭐ |
| `seallms/SeaLLMs-v3-7B-Chat` | 7B | ⭐⭐⭐ Đông Nam Á |

---

## Chiến Lược Tối Ưu Điểm F2

> F2 = (5 × P × R) / (4P + R)  →  **Recall quan trọng gấp đôi Precision**

### Đã làm
1. **Tách đoạn theo khoản** cho điều dài hơn 1.500 ký tự, lặp lại tên điều ở mỗi đoạn
2. **BM25 theo âm tiết + bigram**, có tên văn bản, bỏ dấu câu, mở rộng viết tắt ("DNNVV", "TNDN", "HĐLĐ"...)
3. **Prompt đúng chuẩn cho từng họ embedding** (E5-instruct khác E5 thường và BGE)
4. **Cross-encoder rerank** trên hợp của hai danh sách
5. **Trích dẫn theo tên luật**: "Điều 4 Bộ luật Lao động" không còn khớp nhầm Điều 4 của luật khác

### Có thể làm tiếp
1. **Query expansion**: dùng LLM viết lại câu hỏi đời thường thành thuật ngữ luật
2. **Ngưỡng điểm rerank** để bỏ điều ít liên quan (tăng precision)
3. **Văn bản hợp nhất** để nội dung điều luật phản ánh các lần sửa đổi

---

## Cách Thu Thập Corpus

`src/crawler.py` lấy văn bản từ dataset [`th1nhng0/vietnamese-legal-documents`](https://huggingface.co/datasets/th1nhng0/vietnamese-legal-documents) (CC BY 4.0, bản sao có cấu trúc của vbpl.vn) qua API lọc theo số hiệu, nên chỉ tải vài MB thay vì cả dataset. Không crawl thẳng vbpl.vn vì các URL cũ của cổng này không còn hoạt động.

- **Tách điều**: theo dòng "Điều N" có số tăng dần. Điều của luật khác được trích trong luật sửa đổi nằm nguyên trong điều sửa đổi, không bị tách nhầm.
- **Hiệu lực**: mỗi điều mang trường `status`. Văn bản hết hiệu lực toàn bộ bị loại khi tìm kiếm, trừ khi dùng `--include-expired`. Những chỗ cổng ghi sai được sửa trong `STATUS_OVERRIDES`, kèm căn cứ.

---

## Format Nộp Bài

```json
[
  {
    "id": 1,
    "question": "...",
    "answer": "Theo Điều 4 Luật 04/2017/QH14, doanh nghiệp nhỏ và vừa...",
    "relevant_docs": [
      "04/2017/QH14|Luật 04/2017/QH14 Luật Hỗ trợ doanh nghiệp nhỏ và vừa"
    ],
    "relevant_articles": [
      "04/2017/QH14|Luật 04/2017/QH14 Luật Hỗ trợ doanh nghiệp nhỏ và vừa|Điều 4",
      "04/2017/QH14|Luật 04/2017/QH14 Luật Hỗ trợ doanh nghiệp nhỏ và vừa|Điều 5"
    ]
  }
]
```

---

## Timeline Cuộc Thi

| Ngày | Mốc |
|------|-----|
| 03/06/2026 | Khai mạc, phát đề |
| **30/06/2026** | ⚠️ **Hạn nộp bài** (23:59 ICT) |
| 05/07/2026 | Công bố Top 10 |
| 11/07/2026 | Demo Day + Kết quả chung cuộc |

---

## Checklist Trước Khi Nộp

- [ ] File tên `results.json`
- [ ] Đủ tất cả câu hỏi trong test set (không bỏ sót)
- [ ] Mỗi entry có: `id`, `question`, `answer`, `relevant_docs`, `relevant_articles`
- [ ] Format `relevant_docs`: `"mã|tên văn bản"`
- [ ] Format `relevant_articles`: `"mã|tên văn bản|Điều X"`
- [ ] Nén thành `submission.zip` (không có thư mục con)
- [ ] Nộp tại: http://leaderboard.aiguru.com.vn/
- [ ] Viết working notes paper mô tả phương pháp (bắt buộc để kết quả chính thức)
