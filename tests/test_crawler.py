import json

import pytest

import crawler
from crawler import LawTarget, html_to_text, parse_articles

LAW = LawTarget("1/2020/QH14", "Luật 1/2020/QH14 Luật Mẫu")


def parse(text):
    return {a["article_no"]: a["content"] for a in parse_articles(text, LAW)}


def test_inline_tags_do_not_split_heading():
    html = "<p><b>Điều</b> <span>1</span>. Phạm\n  vi</p><p>Nội <i>dung</i> một.</p><p>Điều 2. Tên<br>Dòng hai</p>"
    assert parse(html_to_text(html)) == {"Điều 1": "Phạm vi\nNội dung một.", "Điều 2": "Tên\nDòng hai"}


def test_cross_reference_at_line_start_is_not_an_article():
    got = parse("Điều 1. A\nTheo quy định tại\nĐiều 2 của Luật này thì\nĐiều 2. B\nnội dung")
    assert got == {"Điều 1": "A\nTheo quy định tại\nĐiều 2 của Luật này thì", "Điều 2": "B\nnội dung"}


def test_quoted_articles_of_amended_law_stay_inside():
    got = parse("Điều 1. Sửa đổi\n“Điều 9. Cũ\nĐiều 25. Cũ khác\nx”\nĐiều 2. Hiệu lực\ny")
    assert list(got) == ["Điều 1", "Điều 2"]
    assert "Điều 25. Cũ khác" in got["Điều 1"]


def test_suffix_source_typo_and_decomposed_unicode():
    import unicodedata
    text = unicodedata.normalize("NFD", "Điều 1. A\nx\nĐiều 1a. B\ny\nĐiêu 2. C\nz")
    assert list(parse(text)) == ["Điều 1", "Điều 1a", "Điều 2"]


def test_trailing_chapter_heading_and_signature_removed():
    got = parse("Điều 1. A\nx\nChương II\nTÊN CHƯƠNG\nĐiều 2. B\ny\n"
                "Luật này được Quốc hội khóa XIV thông qua ngày 1.\nCHỦ TỊCH")
    assert got == {"Điều 1": "A\nx", "Điều 2": "B\ny"}


def test_long_article_is_not_truncated():
    assert len(parse("Điều 1. A\n" + "x " * 5000)["Điều 1"]) > 9000


@pytest.fixture
def corpus(tmp_path, monkeypatch):
    path = tmp_path / "corpus.json"
    monkeypatch.setattr(crawler, "OUT_CORPUS", path)
    crawler.save_corpus([{"law_id": LAW.law_id, "law_name": LAW.law_name,
                          "article_no": "Điều 1", "content": "cũ", "status": ""}])
    return path


def test_failed_download_keeps_existing_data(corpus, monkeypatch):
    def boom(law):
        raise RuntimeError("mạng lỗi")
    monkeypatch.setattr(crawler, "fetch_law", boom)
    assert crawler.run([LAW]) == 1
    assert json.loads(corpus.read_text(encoding="utf-8"))[0]["content"] == "cũ"


def test_bad_txt_keeps_existing_data(corpus, tmp_path):
    txt = tmp_path / "x.txt"
    txt.write_text("không có gì", encoding="utf-8")
    with pytest.raises(SystemExit):
        crawler.add_from_txt(str(txt), LAW)
    assert json.loads(corpus.read_text(encoding="utf-8"))[0]["content"] == "cũ"


def test_same_number_different_kind_is_filtered(monkeypatch):
    rows = [{"id": "1", "loai_van_ban": "Nghị quyết"}, {"id": "2", "loai_van_ban": "Bộ luật"},
            {"id": "3", "loai_van_ban": "Bản dịch văn bản"}]
    monkeypatch.setattr(crawler, "query_dataset", lambda *a: rows)
    assert [d["id"] for d in crawler.find_documents(LAW)] == ["2"]
