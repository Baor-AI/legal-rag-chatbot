#!/usr/bin/env python3
"""
Crawler thu thập corpus pháp luật Việt Nam từ vbpl.vn
======================================================
Cài đặt:
  pip install requests beautifulsoup4 lxml

Cách dùng:
  python crawler.py              # Crawl toàn bộ danh sách
  python crawler.py --check      # Kiểm tra kết nối, tìm dvid (không crawl)
  python crawler.py --resume     # Tiếp tục nếu bị ngắt giữa chừng
  python crawler.py --stats      # Xem thống kê corpus hiện tại
  python crawler.py --txt luatdn.txt --law-id 59/2020/QH14 \
         --name "Luật 59/2020/QH14 Luật Doanh nghiệp"
"""

import argparse
import json
import logging
import re
import time
from dataclasses import dataclass
from pathlib import Path

import requests
from bs4 import BeautifulSoup

# ──────────────────────────────────────────────────────────
#  Cấu hình
# ──────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

CRAWL_DELAY  = 2.5       # giây giữa các request
MAX_CONTENT  = 3000      # ký tự tối đa mỗi điều luật
OUT_CORPUS   = Path("data/corpus.json")
OUT_DVID_MAP = Path("data/dvid_map.json")
Path("data").mkdir(exist_ok=True)

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.5",
    "Accept-Encoding": "gzip, deflate",
})

# ──────────────────────────────────────────────────────────
#  Danh sách văn bản cần crawl (21 văn bản)
# ──────────────────────────────────────────────────────────
@dataclass
class LawTarget:
    law_id:   str
    law_name: str
    dvid:     str = ""   # để trống → tự tìm qua search


TARGET_LAWS: list[LawTarget] = [
    # Doanh nghiệp & Đầu tư
    LawTarget("59/2020/QH14",   "Luật 59/2020/QH14 Luật Doanh nghiệp"),
    LawTarget("61/2020/QH14",   "Luật 61/2020/QH14 Luật Đầu tư"),
    LawTarget("36/2005/QH11",   "Luật 36/2005/QH11 Luật Thương mại"),
    LawTarget("91/2015/QH13",   "Luật 91/2015/QH13 Bộ luật Dân sự"),
    # Hỗ trợ DNNVV
    LawTarget("04/2017/QH14",   "Luật 04/2017/QH14 Luật Hỗ trợ doanh nghiệp nhỏ và vừa"),
    LawTarget("80/2021/NĐ-CP",  "Nghị định 80/2021/NĐ-CP Quy định chi tiết và hướng dẫn thi hành một số điều của Luật Hỗ trợ doanh nghiệp nhỏ và vừa"),
    # Lao động
    LawTarget("45/2019/QH14",   "Luật 45/2019/QH14 Bộ luật Lao động"),
    LawTarget("145/2020/NĐ-CP", "Nghị định 145/2020/NĐ-CP Quy định chi tiết và hướng dẫn thi hành một số điều của Bộ luật Lao động về điều kiện lao động và quan hệ lao động"),
    LawTarget("38/2013/QH13",   "Luật 38/2013/QH13 Luật Việc làm"),
    # Thuế
    LawTarget("14/2008/QH12",   "Luật 14/2008/QH12 Luật Thuế thu nhập doanh nghiệp"),
    LawTarget("32/2013/QH13",   "Luật 32/2013/QH13 Luật sửa đổi bổ sung một số điều của Luật Thuế thu nhập doanh nghiệp"),
    LawTarget("71/2014/QH13",   "Luật 71/2014/QH13 Luật sửa đổi bổ sung một số điều của các Luật về thuế"),
    LawTarget("13/2008/QH12",   "Luật 13/2008/QH12 Luật Thuế giá trị gia tăng"),
    LawTarget("31/2013/QH13",   "Luật 31/2013/QH13 Luật sửa đổi bổ sung một số điều của Luật Thuế giá trị gia tăng"),
    LawTarget("107/2016/QH13",  "Luật 107/2016/QH13 Luật Thuế xuất khẩu thuế nhập khẩu"),
    # Kế toán & Kiểm toán
    LawTarget("88/2015/QH13",   "Luật 88/2015/QH13 Luật Kế toán"),
    LawTarget("67/2011/QH12",   "Luật 67/2011/QH12 Luật Kiểm toán độc lập"),
    # Bảo hiểm
    LawTarget("58/2014/QH13",   "Luật 58/2014/QH13 Luật Bảo hiểm xã hội"),
    LawTarget("25/2008/QH12",   "Luật 25/2008/QH12 Luật Bảo hiểm y tế"),
    # Sở hữu trí tuệ & Chứng khoán
    LawTarget("50/2005/QH11",   "Luật 50/2005/QH11 Luật Sở hữu trí tuệ"),
    LawTarget("54/2019/QH14",   "Luật 54/2019/QH14 Luật Chứng khoán"),
]

# ──────────────────────────────────────────────────────────
#  Bước 1 — Tìm dvid qua trang tìm kiếm vbpl.vn
# ──────────────────────────────────────────────────────────
SEARCH_URL  = "https://vbpl.vn/TW/Pages/vbpq-tim-kiem.aspx"
TOANVAN_URL = "https://vbpl.vn/TW/Pages/vbpq-toan-van.aspx"
DVID_RE     = re.compile(r"dvid=(\d+)", re.IGNORECASE)


def load_dvid_cache() -> dict:
    if OUT_DVID_MAP.exists():
        return json.loads(OUT_DVID_MAP.read_text(encoding="utf-8"))
    return {}


def save_dvid_cache(cache: dict):
    OUT_DVID_MAP.write_text(
        json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def get(url: str, params: dict = None, retries: int = 3):
    for attempt in range(retries):
        try:
            r = SESSION.get(url, params=params, timeout=20)
            r.raise_for_status()
            r.encoding = "utf-8"
            return r
        except requests.RequestException as e:
            wait = 2 ** attempt
            log.warning(f"    Lần {attempt+1}/{retries} thất bại ({e}) — chờ {wait}s")
            time.sleep(wait)
    return None


def find_dvid(law_id: str) -> str | None:
    """Tìm dvid của văn bản trên vbpl.vn bằng cách search theo số hiệu."""
    log.info(f"  🔍 Tìm dvid cho {law_id} ...")

    for params in [{"Key": law_id}, {"Keyword": law_id, "type": "1"}]:
        r = get(SEARCH_URL, params=params)
        if not r:
            continue

        soup = BeautifulSoup(r.text, "html.parser")

        # Ưu tiên tìm link có dvid trong khu vực kết quả
        for a in soup.find_all("a", href=DVID_RE):
            m = DVID_RE.search(a["href"])
            if m:
                dvid = m.group(1)
                log.info(f"  ✓ dvid={dvid}")
                return dvid

        # Fallback: quét toàn bộ HTML
        m = DVID_RE.search(r.text)
        if m:
            dvid = m.group(1)
            log.info(f"  ✓ dvid={dvid} (fallback scan)")
            return dvid

        time.sleep(1)

    log.warning(f"  ✗ Không tìm thấy dvid cho {law_id}")
    return None


# ──────────────────────────────────────────────────────────
#  Bước 2 — Tải toàn văn HTML
# ──────────────────────────────────────────────────────────
def fetch_html(dvid: str) -> str | None:
    url = f"{TOANVAN_URL}?dvid={dvid}"
    log.info(f"  📥 Tải: {url}")
    r = get(url)
    return r.text if r else None


# ──────────────────────────────────────────────────────────
#  Bước 3 — Trích xuất điều luật từ HTML
# ──────────────────────────────────────────────────────────
CONTENT_SELECTORS = [
    {"class_": "toanvan"},
    {"class_": "vbContent"},
    {"class_": "lawContent"},
    {"class_": "content-detail"},
    {"id": "toanvan"},
    {"id": "contentArea"},
    {"id": "divContent"},
]

# Nhận dạng: "Điều 1", "Điều 1a", "Điều 10b", "Điều 1đ", ...
DIEU_RE = re.compile(
    r"(?m)^[ \t]*(Điều\s+\d+\s*[a-zđ]?)\s*[.\-:]?\s*(.*)$",
    re.IGNORECASE,
)


def clean(text: str) -> str:
    text = re.sub(r"[\xa0\u200b\u200c\u200d\ufeff]", " ", text)
    text = re.sub(r"\t", " ", text)
    text = re.sub(r" {2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_body(soup: BeautifulSoup) -> str:
    """Tìm vùng nội dung chính, loại bỏ header/footer/nav."""
    for tag in soup(["script", "style", "nav", "header",
                     "footer", "noscript", "iframe"]):
        tag.decompose()

    for sel in CONTENT_SELECTORS:
        el = soup.find("div", **sel)
        if el:
            txt = el.get_text("\n", strip=True)
            if len(txt) > 300:
                return txt

    body = soup.find("body")
    return body.get_text("\n", strip=True) if body else ""


def parse_articles(html: str, law: LawTarget) -> list[dict]:
    """Tách HTML thành danh sách điều luật cho corpus.json."""
    soup    = BeautifulSoup(html, "html.parser")
    raw     = clean(extract_body(soup))
    matches = list(DIEU_RE.finditer(raw))

    if not matches:
        log.warning("  ⚠ Không tìm thấy điều luật nào — cần kiểm tra thủ công")
        return []

    results = []
    for i, m in enumerate(matches):
        art_no    = re.sub(r"\s+", " ", m.group(1).strip())   # "Điều  1" → "Điều 1"
        art_title = m.group(2).strip() if m.group(2) else ""

        body_start = m.end()
        body_end   = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
        body       = clean(raw[body_start:body_end])

        content = (f"{art_title}. {body}".strip() if art_title else body).strip("., ")

        if len(content) < 20:      # parse lỗi → bỏ qua
            continue

        results.append({
            "law_id":     law.law_id,
            "law_name":   law.law_name,
            "article_no": art_no,
            "content":    content[:MAX_CONTENT],
        })

    log.info(f"  ✓ Trích xuất {len(results)} điều luật")
    return results


# ──────────────────────────────────────────────────────────
#  Bước 4 — I/O corpus
# ──────────────────────────────────────────────────────────
def load_corpus() -> list[dict]:
    if OUT_CORPUS.exists():
        return json.loads(OUT_CORPUS.read_text(encoding="utf-8"))
    return []


def save_corpus(articles: list[dict]):
    OUT_CORPUS.write_text(
        json.dumps(articles, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    log.info(f"  💾 Đã lưu {len(articles)} điều → {OUT_CORPUS}")


# ──────────────────────────────────────────────────────────
#  Crawl một văn bản
# ──────────────────────────────────────────────────────────
def crawl_one(law: LawTarget, dvid_cache: dict) -> list[dict]:
    dvid = law.dvid or dvid_cache.get(law.law_id)

    if not dvid:
        dvid = find_dvid(law.law_id)
        time.sleep(CRAWL_DELAY)
        if not dvid:
            log.error(f"  ✗ Bỏ qua {law.law_id} — không tìm được dvid")
            return []
        dvid_cache[law.law_id] = dvid
        save_dvid_cache(dvid_cache)

    html = fetch_html(dvid)
    time.sleep(CRAWL_DELAY)

    if not html:
        log.error(f"  ✗ Không tải được trang cho dvid={dvid}")
        return []

    return parse_articles(html, law)


# ──────────────────────────────────────────────────────────
#  Fallback thủ công: thêm từ file .txt
# ──────────────────────────────────────────────────────────
def add_from_txt(txt_path: str, law_id: str, law_name: str):
    """
    Dùng khi crawl tự động không lấy được dữ liệu:
      1. Mở luật trên vbpl.vn → Ctrl+A → Ctrl+C → dán vào file .txt
      2. Chạy: python crawler.py --txt <file> --law-id <id> --name <name>
    """
    txt  = Path(txt_path).read_text(encoding="utf-8")
    law  = LawTarget(law_id=law_id, law_name=law_name)
    html = f"<div class='toanvan'>{txt}</div>"
    arts = parse_articles(html, law)

    corpus = [a for a in load_corpus() if a["law_id"] != law_id]
    corpus.extend(arts)
    save_corpus(corpus)
    log.info(f"✅ Đã thêm {len(arts)} điều từ {txt_path}")


# ──────────────────────────────────────────────────────────
#  Runner chính
# ──────────────────────────────────────────────────────────
def run(resume: bool = False):
    dvid_cache = load_dvid_cache()
    corpus     = load_corpus() if resume else []
    done_ids   = {a["law_id"] for a in corpus}

    total = len(TARGET_LAWS)
    for i, law in enumerate(TARGET_LAWS, 1):
        log.info(f"\n[{i}/{total}] {law.law_id} — {law.law_name[:55]}...")

        if resume and law.law_id in done_ids:
            log.info("  ↩ Đã có, bỏ qua")
            continue

        arts = crawl_one(law, dvid_cache)
        corpus.extend(arts)
        save_corpus(corpus)          # lưu sau mỗi văn bản, tránh mất dữ liệu

        if i < total:
            time.sleep(CRAWL_DELAY)

    by_law = {}
    for a in corpus:
        by_law.setdefault(a["law_id"], 0)
        by_law[a["law_id"]] += 1

    print(f"\n{'='*55}")
    print(f"✅ Hoàn thành — {len(corpus)} điều luật từ {len(by_law)} văn bản")
    print(f"{'='*55}")
    for lid, cnt in sorted(by_law.items()):
        print(f"  {lid:<30} {cnt:>4} điều")
    print(f"\n→ Corpus: {OUT_CORPUS.resolve()}")


def print_stats():
    corpus = load_corpus()
    by_law = {}
    for a in corpus:
        by_law.setdefault(a["law_id"], 0)
        by_law[a["law_id"]] += 1
    print(f"\n📊 Corpus: {len(corpus)} điều luật tổng cộng\n")
    for lid, cnt in sorted(by_law.items()):
        print(f"  {lid:<30} {cnt:>4} điều")


# ──────────────────────────────────────────────────────────
#  CLI
# ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    ap = argparse.ArgumentParser(
        description="Crawl corpus pháp luật Việt Nam từ vbpl.vn"
    )
    ap.add_argument("--check",  action="store_true",
                    help="Chỉ kiểm tra kết nối + tìm dvid (5 luật đầu)")
    ap.add_argument("--resume", action="store_true",
                    help="Bỏ qua luật đã crawl, tiếp tục phần còn lại")
    ap.add_argument("--stats",  action="store_true",
                    help="Thống kê corpus hiện tại")
    ap.add_argument("--txt",    metavar="FILE",
                    help="Thêm từ file .txt (dùng với --law-id và --name)")
    ap.add_argument("--law-id", metavar="ID",
                    help="Ký hiệu văn bản, ví dụ: 59/2020/QH14")
    ap.add_argument("--name",   metavar="NAME",
                    help="Tên đầy đủ văn bản")
    args = ap.parse_args()

    if args.stats:
        print_stats()

    elif args.txt:
        if not args.law_id or not args.name:
            ap.error("--txt yêu cầu --law-id VÀ --name")
        add_from_txt(args.txt, args.law_id, args.name)

    elif args.check:
        log.info("🔍 Kiểm tra kết nối (5 luật đầu)...\n")
        cache = load_dvid_cache()
        for law in TARGET_LAWS[:5]:
            dvid = find_dvid(law.law_id)
            if dvid:
                cache[law.law_id] = dvid
            time.sleep(1.5)
        save_dvid_cache(cache)
        print_stats()

    else:
        run(resume=args.resume)
