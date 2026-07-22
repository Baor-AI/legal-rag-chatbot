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

### Tăng Recall (quan trọng nhất):
1. **Mở rộng query**: Viết lại câu hỏi thành nhiều phiên bản (query expansion)
2. **Tăng top_k**: Lấy nhiều ứng viên hơn trước khi rerank
3. **Multi-granularity chunking**: Chunk theo điều + theo khoản
4. **Đồng nghĩa pháp lý**: "DNNVV" = "doanh nghiệp nhỏ và vừa" = "SME"

### Tăng Precision:
1. **Reranker cross-encoder** chất lượng cao
2. **Threshold lọc**: Bỏ điều luật có score thấp hơn ngưỡng
3. **Prompt engineering**: Yêu cầu LLM chỉ trích dẫn điều liên quan nhất

---

## Cách Thu Thập Corpus

```python
# Gợi ý script crawl từ vbpl.vn
import requests
from bs4 import BeautifulSoup

def crawl_law(law_url: str) -> list[dict]:
    """Crawl một văn bản pháp luật từ vbpl.vn"""
    resp = requests.get(law_url, headers={"User-Agent": "Mozilla/5.0"})
    soup = BeautifulSoup(resp.text, "html.parser")

    articles = []
    for article_tag in soup.find_all("div", class_="toanvan"):
        # Tìm số điều "Điều X"
        dieu_match = re.search(r"Điều\s+\d+\w*\.", article_tag.get_text())
        if dieu_match:
            articles.append({
                "law_id":    law_id,     # Từ URL hoặc metadata
                "law_name":  law_name,   # Từ tiêu đề trang
                "article_no": dieu_match.group(0).rstrip("."),
                "content":   article_tag.get_text(strip=True),
            })
    return articles
```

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
