import json

import numpy as np
import pytest

import legal_pipeline as lp
from evaluate import prf2, score_results
from legal_pipeline import Article, extract_articles_from_answer, split_article


def art(law="04/2017/QH14", name="Luật Hỗ trợ doanh nghiệp nhỏ và vừa", no=4, content="x", **kw):
    return Article(law_id=law, law_name=f"Luật {law} {name}", article_no=f"Điều {no}",
                   content=content, **kw)


SME4, SME5 = art(), art(no=5)
LD4 = art("45/2019/QH14", "Bộ luật Lao động", 4)


def cited(answer, arts):
    return extract_articles_from_answer(answer, arts)[1]


# ── trích dẫn ─────────────────────────────────
def test_same_article_number_disambiguated_by_law_name():
    arts = [SME4, LD4]
    assert cited("Theo Điều 4 Bộ luật Lao động thì...", arts) == [LD4.article_id]
    assert cited("Theo khoản 1 điều 4 Luật số 04/2017/QH14...", arts) == [SME4.article_id]
    assert cited("Bộ luật Lao động, tại Điều 4, quy định...", arts) == [LD4.article_id]


def test_ambiguous_citation_keeps_all():
    assert len(cited("Theo Điều 4.", [SME4, LD4])) == 2


def test_article_lists_and_no_prefix_match():
    arts = [SME4, SME5, art(no=45)]
    assert cited("Các Điều 4, 5 của luật", arts) == [SME4.article_id, SME5.article_id]
    assert cited("Điều 45 quy định", arts) == [arts[2].article_id]


def test_no_citation_falls_back_to_top3():
    assert len(cited("Không đủ thông tin.", [art(no=i) for i in range(1, 6)])) == 3


# ── corpus / chunk ────────────────────────────
def test_split_keeps_all_text_and_repeats_title():
    lines = [f"{i}. " + "từ " * 100 for i in range(1, 12)]
    parts = split_article(art(content="Tên điều\n" + "\n".join(lines)), 700)
    assert len(parts) > 1 and len({p.uid for p in parts}) == len(parts)
    assert len({p.article_id for p in parts}) == 1
    assert all(p.content.startswith("Tên điều\n") for p in parts)
    joined = " ".join(p.content for p in parts).split()
    assert joined.count("từ") == 1100


def test_split_single_huge_line():
    parts = split_article(art(content="từ " * 2000), 500)
    assert sum(p.content.split().count("từ") for p in parts) == 2000
    assert max(len(p.content) for p in parts) <= 500


def test_expired_laws_excluded_by_default(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(json.dumps([SME4.model_dump(), LD4.model_copy(
        update={"status": lp.EXPIRED}).model_dump()]), encoding="utf-8")
    assert [a.law_id for a in lp.load_corpus(path)] == [SME4.law_id]
    assert len(lp.load_corpus(path, include_expired=True)) == 2


# ── retrieval ─────────────────────────────────
def test_tokenizer_strips_punctuation_and_expands_abbreviations():
    assert "vừa" in lp.tokenize("nhỏ và vừa?")
    assert "doanh_nghiệp" in lp.tokenize("DNNVV")


def test_dense_search_with_corpus_smaller_than_top_k():
    class Embed:
        def encode(self, texts, **kw):
            return np.array([[1, 0]], dtype="float32")

    got = lp.search_dense("q", np.eye(2, dtype="float32"), [SME4, SME5], Embed(), "m", 20)
    assert [a.uid for a, _ in got] == [SME4.uid, SME5.uid]


def test_embedding_cache_rebuilt_when_corpus_changes(tmp_path):
    calls = []

    class Embed:
        def encode(self, texts, **kw):
            calls.append(len(texts))
            return np.ones((len(texts), 2), dtype="float32")

    folder = tmp_path / "thư mục"
    lp.build_embeddings([SME4], Embed(), "m", folder)
    lp.build_embeddings([SME4], Embed(), "m", folder)
    assert calls == [1]
    assert lp.build_embeddings([SME4, SME5], Embed(), "m", folder).shape == (2, 2)


def test_take_articles_limits():
    chunks = [SME4, SME4.model_copy(update={"part": 1}), SME5, LD4]
    assert lp.take_articles(chunks, 2) == chunks[:3]
    assert lp.take_articles(chunks, 9, max_chunks=2) == chunks[:2]


# ── chạy hàng loạt ────────────────────────────
class FakeGenerator:
    def __init__(self, fail_at=None):
        self.asked, self.fail_at = [], fail_at

    def answer(self, question, chunks, max_new_tokens):
        if len(self.asked) == self.fail_at:
            raise KeyboardInterrupt
        self.asked.append(question)
        return "Theo Điều 4."


def test_batch_resumes_after_interruption(tmp_path):
    cfg = {**lp.CFG, "test_path": tmp_path / "q.json", "output_path": tmp_path / "out/results.json"}
    cfg["test_path"].write_text(json.dumps(
        [{"id": i, "question": f"doanh nghiệp {i}"} for i in range(1, 4)]), encoding="utf-8")
    retriever = lp.Retriever([SME4, SME5, LD4], cfg, bm25_only=True)

    with pytest.raises(KeyboardInterrupt):
        lp.run_batch(retriever, FakeGenerator(fail_at=2), cfg, "k")
    second = FakeGenerator()
    lp.run_batch(retriever, second, cfg, "k")
    assert second.asked == ["doanh nghiệp 3"]

    out = json.loads(cfg["output_path"].read_text(encoding="utf-8"))
    assert [o["id"] for o in out] == [1, 2, 3]
    assert set(out[0]) == {"id", "question", "answer", "relevant_docs", "relevant_articles"}


def test_partial_from_other_config_is_ignored(tmp_path):
    p = tmp_path / "x.jsonl"
    p.write_text("khác\n{}\n", encoding="utf-8")
    assert lp.load_partial(p, "k") == {}


# ── chấm điểm ─────────────────────────────────
def test_f2():
    assert prf2(["a", "b"], ["a"]) == pytest.approx((0.5, 1.0, 5 / 6))
    assert prf2([], ["a"]) == (0, 0, 0)
    gold = [{"id": 1, "relevant_articles": ["a"]}, {"id": 2, "relevant_articles": ["b"]}]
    assert score_results(gold, [{"id": 1, "relevant_articles": ["a"]}])[2] == 0.5
