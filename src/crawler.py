#!/usr/bin/env python3
"""
Thu thập corpus pháp luật Việt Nam
==================================
Nguồn: dataset th1nhng0/vietnamese-legal-documents trên HuggingFace (CC BY 4.0),
bản sao có cấu trúc của vbpl.vn. Không crawl thẳng vbpl.vn nữa vì cổng này đã
đổi sang giao diện mới: mọi URL cũ (vbpq-toan-van.aspx?dvid=...) đều chuyển về
trang chủ. Chỉ tải đúng các văn bản cần, không phải tải cả dataset.

Cách dùng:
  python src/crawler.py              # Tải (lại) toàn bộ danh sách
  python src/crawler.py --resume     # Chỉ tải văn bản còn thiếu
  python src/crawler.py --check      # Tra danh sách trên nguồn, không ghi gì
  python src/crawler.py --stats      # Thống kê corpus hiện tại
  python src/crawler.py --law-id 38/2019/QH14 --name "Luật 38/2019/QH14 Luật Quản lý thuế"
  python src/crawler.py --txt gtgt.txt --law-id 48/2024/QH15 \
         --name "Luật 48/2024/QH15 Luật Thuế giá trị gia tăng"
"""

import argparse
import json
import logging
import os
import re
import sys
import time
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import requests
from bs4 import BeautifulSoup, NavigableString

log = logging.getLogger("crawler")

ROOT       = Path(__file__).resolve().parent.parent
OUT_CORPUS = ROOT / "data/corpus.json"
DATASET    = "th1nhng0/vietnamese-legal-documents"
API_URL    = "https://datasets-server.huggingface.co/filter"
WORKERS    = 4


@dataclass(frozen=True)
class LawTarget:
    law_id:   str
    law_name: str


TARGET_LAWS: list[LawTarget] = [
    LawTarget("59/2020/QH14", "Luật 59/2020/QH14 Luật Doanh nghiệp"),
    LawTarget("61/2020/QH14", "Luật 61/2020/QH14 Luật Đầu tư"),
    LawTarget("36/2005/QH11", "Luật 36/2005/QH11 Luật Thương mại"),
    LawTarget("91/2015/QH13", "Luật 91/2015/QH13 Bộ luật Dân sự"),
    LawTarget("04/2017/QH14", "Luật 04/2017/QH14 Luật Hỗ trợ doanh nghiệp nhỏ và vừa"),
    LawTarget("80/2021/NĐ-CP", "Nghị định 80/2021/NĐ-CP Quy định chi tiết và hướng dẫn thi hành một số điều của Luật Hỗ trợ doanh nghiệp nhỏ và vừa"),
    LawTarget("45/2019/QH14", "Luật 45/2019/QH14 Bộ luật Lao động"),
    LawTarget("145/2020/NĐ-CP", "Nghị định 145/2020/NĐ-CP Quy định chi tiết và hướng dẫn thi hành một số điều của Bộ luật Lao động về điều kiện lao động và quan hệ lao động"),
    LawTarget("38/2013/QH13", "Luật 38/2013/QH13 Luật Việc làm"),
    LawTarget("14/2008/QH12", "Luật 14/2008/QH12 Luật Thuế thu nhập doanh nghiệp"),
    LawTarget("32/2013/QH13", "Luật 32/2013/QH13 Luật sửa đổi bổ sung một số điều của Luật Thuế thu nhập doanh nghiệp"),
    LawTarget("71/2014/QH13", "Luật 71/2014/QH13 Luật sửa đổi bổ sung một số điều của các Luật về thuế"),
    LawTarget("13/2008/QH12", "Luật 13/2008/QH12 Luật Thuế giá trị gia tăng"),
    LawTarget("31/2013/QH13", "Luật 31/2013/QH13 Luật sửa đổi bổ sung một số điều của Luật Thuế giá trị gia tăng"),
    LawTarget("107/2016/QH13", "Luật 107/2016/QH13 Luật Thuế xuất khẩu thuế nhập khẩu"),
    LawTarget("88/2015/QH13", "Luật 88/2015/QH13 Luật Kế toán"),
    LawTarget("67/2011/QH12", "Luật 67/2011/QH12 Luật Kiểm toán độc lập"),
    LawTarget("58/2014/QH13", "Luật 58/2014/QH13 Luật Bảo hiểm xã hội"),
    LawTarget("25/2008/QH12", "Luật 25/2008/QH12 Luật Bảo hiểm y tế"),
    LawTarget("50/2005/QH11", "Luật 50/2005/QH11 Luật Sở hữu trí tuệ"),
    LawTarget("54/2019/QH14", "Luật 54/2019/QH14 Luật Chứng khoán"),
    # Luật mới thay thế / sửa đổi các văn bản ở trên
    LawTarget("143/2025/QH15", "Luật 143/2025/QH15 Luật Đầu tư"),
    LawTarget("76/2025/QH15", "Luật 76/2025/QH15 Luật sửa đổi bổ sung một số điều của Luật Doanh nghiệp"),
    LawTarget("74/2025/QH15", "Luật 74/2025/QH15 Luật Việc làm"),
    LawTarget("67/2025/QH15", "Luật 67/2025/QH15 Luật Thuế thu nhập doanh nghiệp"),
    LawTarget("48/2024/QH15", "Luật 48/2024/QH15 Luật Thuế giá trị gia tăng"),
    LawTarget("149/2025/QH15", "Luật 149/2025/QH15 Luật sửa đổi bổ sung một số điều của Luật Thuế giá trị gia tăng"),
    LawTarget("41/2024/QH15", "Luật 41/2024/QH15 Luật Bảo hiểm xã hội"),
    # Ngân hàng, tín dụng, thanh toán, phòng chống rửa tiền
    LawTarget("32/2024/QH15", "Luật 32/2024/QH15 Luật Các tổ chức tín dụng"),
    LawTarget("96/2025/QH15", "Luật 96/2025/QH15 Luật sửa đổi bổ sung một số điều của Luật Các tổ chức tín dụng"),
    LawTarget("46/2010/QH12", "Luật 46/2010/QH12 Luật Ngân hàng Nhà nước Việt Nam"),
    LawTarget("14/2022/QH15", "Luật 14/2022/QH15 Luật Phòng, chống rửa tiền"),
    LawTarget("19/2023/NĐ-CP", "Nghị định 19/2023/NĐ-CP Quy định chi tiết một số điều của Luật Phòng, chống rửa tiền"),
    LawTarget("27/2025/TT-NHNN", "Thông tư 27/2025/TT-NHNN Hướng dẫn thực hiện một số điều của Luật Phòng, chống rửa tiền"),
    LawTarget("111/2025/QH15", "Luật 111/2025/QH15 Luật Bảo hiểm tiền gửi"),
    LawTarget("91/2025/QH15", "Luật 91/2025/QH15 Luật Bảo vệ dữ liệu cá nhân"),
    LawTarget("52/2024/NĐ-CP", "Nghị định 52/2024/NĐ-CP Quy định về thanh toán không dùng tiền mặt"),
    LawTarget("21/2021/NĐ-CP", "Nghị định 21/2021/NĐ-CP Quy định thi hành Bộ luật Dân sự về bảo đảm thực hiện nghĩa vụ"),
    LawTarget("39/2016/TT-NHNN", "Thông tư 39/2016/TT-NHNN Quy định về hoạt động cho vay của tổ chức tín dụng, chi nhánh ngân hàng nước ngoài đối với khách hàng"),
    LawTarget("06/2023/TT-NHNN", "Thông tư 06/2023/TT-NHNN Sửa đổi, bổ sung một số điều của Thông tư 39/2016/TT-NHNN về hoạt động cho vay"),
    LawTarget("43/2016/TT-NHNN", "Thông tư 43/2016/TT-NHNN Quy định cho vay tiêu dùng của công ty tài chính"),
    LawTarget("17/2024/TT-NHNN", "Thông tư 17/2024/TT-NHNN Quy định việc mở và sử dụng tài khoản thanh toán"),
    LawTarget("18/2024/TT-NHNN", "Thông tư 18/2024/TT-NHNN Quy định về hoạt động thẻ ngân hàng"),
    LawTarget("48/2018/TT-NHNN", "Thông tư 48/2018/TT-NHNN Quy định về tiền gửi tiết kiệm"),
]

# Tình trạng hiệu lực trên vbpl.vn bị sai so với chính văn bản luật.
STATUS_OVERRIDES = {
    # Khoản 2 Điều 19 Luật 67/2025/QH15: Luật 14/2008/QH12 (đã sửa đổi theo Luật
    # 32/2013/QH13...) hết hiệu lực từ 01/10/2025. Cổng ghi "hết hiệu lực một phần".
    "14/2008/QH12": "Hết hiệu lực toàn bộ",
    "32/2013/QH13": "Hết hiệu lực toàn bộ",
    # Khoản 2 Điều 54 Luật 74/2025/QH15 chỉ bãi bỏ Luật Việc làm 38/2013/QH13;
    # Luật BHXH 2024 chỉ được nhắc tới. Cổng ghi nhầm là "hết hiệu lực toàn bộ".
    "41/2024/QH15": "Còn hiệu lực",
    # Nghị định có hiệu lực từ 01/7/2024 (điều khoản thi hành); cổng chưa cập nhật.
    "52/2024/NĐ-CP": "Còn hiệu lực",
}


# ──────────────────────────────────────────────────────────
#  Bước 1: Tải văn bản
# ──────────────────────────────────────────────────────────
def query_dataset(config: str, column: str, value: str, retries: int = 6) -> list[dict]:
    """Lọc một config theo giá trị cột. API trả 5xx/429 khi index đang nạp nên cần thử lại."""
    params = {
        "dataset": DATASET, "config": config, "split": "data",
        "where": "\"{}\"='{}'".format(column, value.replace("'", "''")),
    }
    error = None
    for attempt in range(retries):
        if attempt:
            time.sleep(min(2 ** attempt, 15))
        try:
            r = requests.get(API_URL, params=params, timeout=45)
        except requests.RequestException as e:
            error = e
            continue
        if r.ok:
            return [row["row"] for row in r.json()["rows"]]
        error = f"HTTP {r.status_code}"
        if r.status_code < 500 and r.status_code != 429:
            break
    raise RuntimeError(f"Không truy vấn được dataset ({error})")


def find_documents(law: LawTarget) -> list[dict]:
    """
    Metadata các bản ghi đúng số hiệu VÀ đúng loại văn bản. Cần lọc loại vì
    luật và nghị quyết có thể trùng số (91/2015/QH13), và có cả bản dịch tiếng Anh.
    """
    kinds = {"luật", "bộ luật"} if law.law_name.startswith("Luật") else {
        law.law_name.split(law.law_id)[0].strip().lower()}
    return [r for r in query_dataset("metadata", "so_ky_hieu", law.law_id)
            if (r["loai_van_ban"] or "").strip().lower() in kinds]


def fetch_law(law: LawTarget) -> list[dict]:
    """Tải và tách điều. Một số hiệu có thể có bản ghi rỗng, nên lấy bản nhiều điều nhất."""
    docs = find_documents(law)
    if not docs:
        raise RuntimeError("không có trên nguồn")
    best: list[dict] = []
    for doc in docs:
        status = STATUS_OVERRIDES.get(law.law_id, doc["tinh_trang_hieu_luc"] or "")
        for row in query_dataset("content", "id", doc["id"]):
            arts = parse_articles(html_to_text(row["content_html"] or ""), law, status)
            best = max(best, arts, key=len)
    if not best:
        raise RuntimeError("nguồn có bản ghi nhưng thiếu toàn văn, hãy thêm bằng --txt")
    return best


# ──────────────────────────────────────────────────────────
#  Bước 2: Tách điều luật
# ──────────────────────────────────────────────────────────
BLOCK_TAGS = ["p", "div", "tr", "li", "table", "h1", "h2", "h3", "h4", "h5", "h6"]

# "Điều 1. Tên điều" / "Điều 1a:" / "Điều 1" đứng riêng một dòng. Dòng bắt đầu
# bằng tham chiếu ("Điều 5 của Luật này") hoặc trong ngoặc kép không khớp.
# Nguồn có chỗ gõ sai thành "Điêu" (Điều 38 Luật BHXH 2024).
DIEU_RE = re.compile(r"^Đi[ềê]u\s+(\d+)([a-zđ]?)\s*(?:[.:]\s*(.*)|)$", re.IGNORECASE)
HEADING_RE = re.compile(r"^(Phần|Chương|Mục|Tiểu mục)\s+(thứ\s+\w+|[IVXLC]+|\d+)\b", re.IGNORECASE)
CLOSING_RE = re.compile(r"^(Bộ luật|Luật) này (đã )?được Quốc hội.*thông qua", re.IGNORECASE)


def clean_line(text: str) -> str:
    text = re.sub(r"[\u200b-\u200d\ufeff]", "", unicodedata.normalize("NFC", text))
    return re.sub(r"\s+", " ", text).strip()


def html_to_text(html: str) -> str:
    """Mỗi khối HTML thành một dòng; thẻ inline (<b>, <a>, <span>) không ngắt dòng."""
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "head"]):
        tag.decompose()
    for node in soup.find_all(string=True):
        node.replace_with(NavigableString(re.sub(r"\s+", " ", node)))
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for td in soup.find_all(["td", "th"]):
        td.append(" ")
    for tag in soup.find_all(BLOCK_TAGS):
        tag.insert_before("\n")
        tag.append("\n")
    return soup.get_text()


def parse_articles(text: str, law: LawTarget, status: str = "") -> list[dict]:
    """
    Tách theo "Điều N" với số tăng dần. Luật sửa đổi chứa nguyên văn điều của
    luật khác ("Điều 25. ..." nằm trong Điều 1); số nhảy cóc là dấu hiệu của
    đoạn trích đó nên giữ nó trong điều hiện tại thay vì tạo điều giả.
    """
    lines = [ln for ln in map(clean_line, text.split("\n")) if ln]
    articles: list[tuple[str, list[str]]] = []
    last, last_suffix = 0, ""
    for line in lines:
        m = DIEU_RE.match(line)
        if m:
            num, suffix = int(m[1]), m[2].lower()
            is_next = last < num <= last + 2
            is_inserted = num == last and suffix > last_suffix
            if is_next or is_inserted:
                last, last_suffix = num, suffix
                articles.append((f"Điều {num}{suffix}", [m[3]] if m[3] else []))
                continue
        if articles:
            articles[-1][1].append(line)

    results = []
    for i, (article_no, body) in enumerate(articles):
        if i == len(articles) - 1:      # bỏ phần ký ban hành ở cuối văn bản
            end = next((k for k, ln in enumerate(body) if CLOSING_RE.match(ln)), len(body))
            body = body[:end]
        else:                           # bỏ tiêu đề chương/mục của phần kế tiếp
            tail = max(1, len(body) - 6)
            cut = next((k for k in range(tail, len(body)) if HEADING_RE.match(body[k])), len(body))
            body = body[:cut]
        content = "\n".join(body).strip()
        if content:
            results.append({
                "law_id": law.law_id, "law_name": law.law_name,
                "article_no": article_no, "content": content, "status": status,
            })
    return results


# ──────────────────────────────────────────────────────────
#  Bước 3: Đọc/ghi corpus
# ──────────────────────────────────────────────────────────
def load_corpus() -> list[dict]:
    if OUT_CORPUS.exists():
        return json.loads(OUT_CORPUS.read_text(encoding="utf-8"))
    return []


def save_corpus(articles: list[dict]):
    """Ghi qua file tạm để bị ngắt giữa chừng cũng không hỏng corpus cũ."""
    OUT_CORPUS.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT_CORPUS.with_suffix(".tmp")
    tmp.write_text(json.dumps(articles, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, OUT_CORPUS)


def replace_law(corpus: list[dict], law_id: str, arts: list[dict]) -> list[dict]:
    return [a for a in corpus if a["law_id"] != law_id] + arts


def print_stats():
    corpus = load_corpus()
    counts = Counter(a["law_id"] for a in corpus)
    info = {a["law_id"]: a for a in corpus}
    print(f"\n📊 {len(corpus)} điều luật từ {len(counts)} văn bản\n")
    for law_id, n in counts.items():
        print(f"  {law_id:<16}{n:>4} điều  {info[law_id].get('status') or '(không rõ hiệu lực)'}")


# ──────────────────────────────────────────────────────────
#  Lệnh
# ──────────────────────────────────────────────────────────
def run(targets: list[LawTarget], resume: bool = False) -> int:
    """Văn bản tải lỗi thì giữ nguyên bản cũ trong corpus. Trả về số văn bản lỗi."""
    corpus = load_corpus()
    if resume:
        have = {a["law_id"] for a in corpus}
        targets = [t for t in targets if t.law_id not in have]

    def attempt(law):
        try:
            return law, fetch_law(law), None
        except Exception as e:      # một văn bản lỗi không được làm hỏng cả lượt
            return law, [], e

    failed = []
    with ThreadPoolExecutor(WORKERS) as pool:
        for law, arts, error in pool.map(attempt, targets):
            if error:
                log.error("✗ %s: %s", law.law_name, error)
                failed.append(law)
                continue
            corpus = replace_law(corpus, law.law_id, arts)
            save_corpus(corpus)
            log.info("✓ %s: %d điều", law.law_name[:70], len(arts))

    print_stats()
    if failed:
        print(f"\n⚠ {len(failed)} văn bản chưa có: " + ", ".join(f.law_id for f in failed))
    return len(failed)


def check(targets: list[LawTarget]):
    for law in targets:
        docs = find_documents(law)
        print(f"{'✓' if docs else '✗'} {law.law_name[:80]}  "
              + "; ".join(f"id={d['id']} {d['tinh_trang_hieu_luc']}" for d in docs))


def add_from_txt(txt_path: str, law: LawTarget):
    """Mở văn bản trên vbpl.vn, copy toàn văn vào file .txt (UTF-8) rồi nạp."""
    arts = parse_articles(Path(txt_path).read_text(encoding="utf-8-sig"), law)
    if not arts:
        raise SystemExit(f"Không tìm thấy điều luật nào trong {txt_path}, corpus giữ nguyên.")
    save_corpus(replace_law(load_corpus(), law.law_id, arts))
    print(f"✅ Đã nạp {len(arts)} điều từ {txt_path}")


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    ap = argparse.ArgumentParser(description="Thu thập corpus pháp luật Việt Nam")
    ap.add_argument("--check", action="store_true", help="Tra danh sách trên nguồn, không ghi")
    ap.add_argument("--resume", action="store_true", help="Chỉ tải văn bản còn thiếu")
    ap.add_argument("--stats", action="store_true", help="Thống kê corpus hiện tại")
    ap.add_argument("--txt", metavar="FILE", help="Nạp từ file .txt (cần --law-id và --name)")
    ap.add_argument("--law-id", metavar="ID", help="Số hiệu, ví dụ 59/2020/QH14")
    ap.add_argument("--name", metavar="NAME", help='Ví dụ "Luật 59/2020/QH14 Luật Doanh nghiệp"')
    args = ap.parse_args(argv)

    if bool(args.law_id) != bool(args.name) or (args.txt and not args.law_id):
        ap.error("cần có đủ --law-id và --name")
    targets = [LawTarget(args.law_id, args.name)] if args.law_id else TARGET_LAWS

    if args.stats:
        print_stats()
    elif args.txt:
        add_from_txt(args.txt, targets[0])
    elif args.check:
        check(targets)
    else:
        return 1 if run(targets, resume=args.resume) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
