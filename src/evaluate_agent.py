"""
Đánh giá agent
==============
  python src/evaluate_agent.py               # Chọn nhánh + đọc số tiền, không cần GPU
  python src/evaluate_agent.py --refusal     # Chọn và kiểm tra ngưỡng từ chối (cần reranker)
  python src/evaluate_agent.py --generate http://localhost:11434/v1 --llm qwen2.5:1.5b
                                             # Chất lượng trích dẫn của LLM

Ngưỡng chọn trên eval/gold.json + unanswerable_dev, rồi báo kết quả trên
eval/banking_gold.json + unanswerable_test. Hai phần không chung câu nào, nên
số ở phần test không bị đẹp lên do chọn ngưỡng.
"""

import argparse
import json
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

from agent import BankingAgent, route_by_rules
from finance import parse_loan
from legal_pipeline import CFG, ROOT, RemoteGenerator, Retriever, load_corpus


def read(name: str):
    return json.loads((ROOT / "eval" / name).read_text(encoding="utf-8"))


def check_routing(cases: list[dict]) -> tuple[int, int, int]:
    """(đúng nhánh, đúng thông số vay, số câu có tính tiền)"""
    routed = parsed = loans = 0
    for c in cases:
        got = route_by_rules(c["q"])
        routed += got == c["route"]
        if got != c["route"]:
            print(f"  ✗ {got} (đúng: {c['route']}): {c['q']}")
        if "loan" in c:
            loans += 1
            t, _ = parse_loan(c["q"])
            want = c["loan"]
            ok = (t is None) if want is None else (
                t is not None and (t.principal, t.annual_rate, t.months)
                == (want[0], Decimal(want[1]), want[2]))
            parsed += ok
            if not ok:
                print(f"  ✗ đọc sai thông số ({t}): {c['q']}")
    return routed, parsed, loans


def rates(pos: list[float], neg: list[float], threshold: float) -> tuple[float, float]:
    """(tỷ lệ câu trả lời được mà bị giữ lại đúng, tỷ lệ câu ngoài phạm vi bị từ chối đúng)"""
    return (sum(s >= threshold for s in pos) / len(pos),
            sum(s < threshold for s in neg) / len(neg))


def choose_threshold(pos: list[float], neg: list[float]) -> float:
    """Cân bằng hai loại sai; nằm giữa hai điểm liền nhau để không bám sát một câu."""
    xs = sorted(set(pos + neg))
    mids = [(a + b) / 2 for a, b in zip(xs, xs[1:])]
    return max(mids, key=lambda t: sum(rates(pos, neg, t)))


def check_generation(agent: BankingAgent, gold: list[dict], out_path: Path | None = None) -> dict:
    """
    Bao nhiêu câu LLM qua được bước verify, và trích có trúng điều đúng không.
    Từng câu trả lời được ghi ra out_path để người đọc lại: trích đúng điều chưa
    chắc đã diễn giải đúng.
    """
    outcomes, hits, ms, rows = Counter(), 0, [], []
    for g in gold:
        out = agent.ask(g["question"])
        hit = bool({c.article_id for c in out.citations} & set(g["relevant_articles"]))
        outcomes[out.outcome] += 1
        if out.outcome == "answered":
            hits += hit
            ms.append(out.timings_ms.get("generate", 0))
        rows.append({"question": g["question"], "outcome": out.outcome, "score": out.score,
                     "cited_correct": hit, "expected": g["relevant_articles"],
                     "cited": [c.article_id for c in out.citations],
                     "answer": out.answer, "warnings": out.warnings})
        print(f"  [{out.outcome}] {g['question']}  " + " ".join(
            w for w in out.warnings if w.startswith("Đã bỏ")), flush=True)
        if out_path:            # ghi sau mỗi câu, bị ngắt giữa chừng vẫn còn kết quả
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {"questions": len(gold), "answered": outcomes["answered"], "cited_correct": hits,
               "blocked": outcomes["extractive"], "refused": outcomes["refused"],
               "median_ms": sorted(ms)[len(ms) // 2] if ms else None}
    print(f"{len(gold)} câu: trả lời {summary['answered']} (trích trúng điều đúng {hits}), "
          f"bị kiểm tra chặn {summary['blocked']}, từ chối {summary['refused']} | "
          f"trung vị {summary['median_ms']} ms/câu")
    return summary


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Đánh giá agent")
    ap.add_argument("--refusal", action="store_true")
    ap.add_argument("--generate", metavar="URL", help="API kiểu OpenAI")
    ap.add_argument("--llm", default=CFG["gen_model"])
    ap.add_argument("--no-rerank", action="store_true")
    ap.add_argument("--out", type=Path, help="Lưu câu trả lời của --generate ra file JSON")
    ap.add_argument("--limit", type=int, help="Chỉ chạy N câu đầu của --generate")
    ap.add_argument("--embed-model", default="BAAI/bge-m3")
    args = ap.parse_args(argv)
    cases = read("agent_cases.json")

    routed, parsed, loans = check_routing(cases["routing"])
    print(f"Chọn nhánh: {routed}/{len(cases['routing'])} | đọc thông số vay: {parsed}/{loans}")
    if not (args.refusal or args.generate):
        return

    r = Retriever(load_corpus(CFG["corpus_path"]), {**CFG, "embed_model": args.embed_model},
                  use_reranker=args.refusal or not args.no_rerank)
    if args.generate:
        llm = RemoteGenerator(args.generate, args.llm, timeout=180)
        # Không có reranker thì score là None và ngưỡng tự bị bỏ qua
        check_generation(BankingAgent(r, llm, min_score=CFG["min_score"]),
                         read("banking_gold.json")[:args.limit], args.out)
    if not args.refusal:
        return

    def scores(questions):
        return [r.search_scored(q)[1] for q in questions]

    dev = scores(g["question"] for g in read("gold.json")), scores(cases["unanswerable_dev"])
    test = (scores(g["question"] for g in read("banking_gold.json")),
            scores(cases["unanswerable_test"]))
    t = choose_threshold(*dev)
    print(f"Ngưỡng chọn trên dev: {t:.3f}")
    for name, (pos, neg) in (("dev", dev), ("test", test)):
        kept, refused = rates(pos, neg, t)
        print(f"  {name}: giữ {kept:.1%} trong {len(pos)} câu trả lời được, "
              f"từ chối {refused:.1%} trong {len(neg)} câu ngoài phạm vi")
    for q, s in zip(cases["unanswerable_test"], test[1]):
        if s >= t:
            print(f"  lọt lưới ({s:.2f}): {q}")
    for g, s in zip(read("banking_gold.json"), test[0]):
        if s < t:
            print(f"  từ chối nhầm ({s:.2f}): {g['question']}")


if __name__ == "__main__":
    main()
