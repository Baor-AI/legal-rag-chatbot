"""
Đánh giá pipeline
=================
  python src/evaluate.py --bm25-only          # Đo retrieval, không cần GPU
  python src/evaluate.py                      # Đo retrieval đầy đủ (dense + rerank)
  python src/evaluate.py --ablation           # So BM25 / hybrid / hybrid + rerank
  python src/evaluate.py --results outputs/results.json   # Chấm file kết quả (P/R/F2)

Bộ câu hỏi mặc định: eval/gold.json. Có thể thay bằng --gold; mỗi phần tử cần
id, question và relevant_articles.
"""

import argparse
import copy
import json
import sys
import time
from pathlib import Path

from legal_pipeline import CFG, ROOT, Retriever, load_corpus


def prf2(predicted: list[str], gold: list[str]) -> tuple[float, float, float]:
    pred, true = set(predicted), set(gold)
    tp = len(pred & true)
    p = tp / len(pred) if pred else 0.0
    r = tp / len(true) if true else 0.0
    f2 = 5 * p * r / (4 * p + r) if tp else 0.0
    return p, r, f2


def mean(xs) -> float:
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def score_results(gold: list[dict], results: list[dict]) -> tuple[float, float, float]:
    """Trung bình macro; câu bị thiếu trong results tính 0 điểm."""
    by_id = {r["id"]: r["relevant_articles"] for r in results}
    rows = [prf2(by_id.get(g["id"], []), g["relevant_articles"]) for g in gold]
    return tuple(mean(r[i] for r in rows) for i in range(3))


def rank_metrics(gold: list[dict], rankings: list[list[str]]) -> dict[str, float]:
    out = {f"Recall@{k}": mean(prf2(r[:k], g["relevant_articles"])[1]
                               for g, r in zip(gold, rankings)) for k in (1, 3, 5, 8)}
    out["MRR"] = mean(
        next((1 / i for i, a in enumerate(r, 1) if a in g["relevant_articles"]), 0.0)
        for g, r in zip(gold, rankings))
    return out


def rank_all(retriever: Retriever, gold: list[dict]) -> list[list[str]]:
    return [list(dict.fromkeys(c.article_id for c in retriever.search(g["question"])))
            for g in gold]


def ablation(full: Retriever, gold: list[dict]):
    """Cùng corpus và model, chỉ bật/tắt từng bước."""
    bm25, hybrid = copy.copy(full), copy.copy(full)
    bm25.embeddings = bm25.reranker = hybrid.reranker = None
    full.search(gold[0]["question"])        # lần gọi GPU đầu tiên chậm, không tính giờ
    for name, r in (("BM25", bm25), ("Hybrid", hybrid), ("Hybrid + rerank", full)):
        start = time.perf_counter()
        rankings = rank_all(r, gold)
        ms = (time.perf_counter() - start) * 1000 / len(gold)
        print(f"  {name:<16}" + "  ".join(
            f"{k}={v:.3f}" for k, v in rank_metrics(gold, rankings).items()) + f"  {ms:.0f} ms/câu")


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Đánh giá pipeline")
    ap.add_argument("--gold", type=Path, default=ROOT / "eval/gold.json")
    ap.add_argument("--results", type=Path, help="Chấm file kết quả có sẵn")
    ap.add_argument("--bm25-only", action="store_true")
    ap.add_argument("--ablation", action="store_true", help="So sánh ba cấu hình tìm kiếm")
    ap.add_argument("--no-rerank", action="store_true")
    ap.add_argument("--include-expired", action="store_true")
    ap.add_argument("--embed-model", default=CFG["embed_model"])
    ap.add_argument("--verbose", action="store_true", help="In các câu tìm sót")
    args = ap.parse_args(argv)
    gold = json.loads(args.gold.read_text(encoding="utf-8"))

    if args.results:
        p, r, f2 = score_results(gold, json.loads(args.results.read_text(encoding="utf-8")))
        print(f"{len(gold)} câu | P={p:.3f}  R={r:.3f}  F2={f2:.3f}")
        return

    articles = load_corpus(CFG["corpus_path"], args.include_expired)
    missing = {a for g in gold for a in g["relevant_articles"]} - {a.article_id for a in articles}
    if missing:
        print(f"⚠ {len(missing)} điều trong bộ đánh giá không có trong corpus: {sorted(missing)}")

    retriever = Retriever(articles, {**CFG, "embed_model": args.embed_model},
                          args.bm25_only, not args.no_rerank)
    if args.ablation:
        print(f"{len(gold)} câu trong {args.gold.name}")
        ablation(retriever, gold)
        return
    rankings = rank_all(retriever, gold)
    for g, ranking in zip(gold, rankings):
        lost = set(g["relevant_articles"]) - set(ranking)
        if args.verbose and lost:
            print(f"  ✗ {g['question']}\n      sót: {'; '.join(sorted(lost))}")
    print(f"{len(gold)} câu | " + "  ".join(
        f"{k}={v:.3f}" for k, v in rank_metrics(gold, rankings).items()))


if __name__ == "__main__":
    main()
