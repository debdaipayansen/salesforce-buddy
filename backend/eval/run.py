"""Run the evaluation.

Examples (from the backend folder):
  python -m eval.run --retrieval-only                       # IR metrics for S0-S4, no API calls
  python -m eval.run --systems S0,S1,S2 --split dev --limit 10   # small paid trial run
  python -m eval.run                                         # full run on the test split
  python -m eval.run --ablations                             # S0-S4 plus the four S4 ablations
  python -m eval.run --embedder hashing --reranker overlap --retrieval-only   # offline smoke test
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from . import report
from .benchmark import load_benchmark
from .ingest import load_corpus
from .llm_calls import CachedLLM, answer, answer_scores, judge
from .metrics import retrieval_scores
from .retrievers import make_embedder, make_reranker
from .systems import ABLATIONS, ALL_SYSTEMS, SYSTEMS, Retriever

RESULTS_DIR = Path(__file__).resolve().parent / "results"
OFFLINE_STANDINS = {"hashing", "overlap"}


def tune_threshold(retriever: Retriever, items: list[dict], system: str = "S4") -> dict:
    """Pick the abstention threshold on the dev split: the score cut-off that best
    separates answerable from unanswerable questions (balanced accuracy).
    Uses retrieval only, so it costs nothing."""
    cfg = ALL_SYSTEMS[system]
    pts = []
    for it in items:
        r = retriever.retrieve(cfg, it["question"], threshold=None)
        pts.append((r.top_score if r.top_score is not None else float("-inf"), it["type"] == "unanswerable"))
    n_un = sum(1 for _, u in pts if u)
    n_ans = len(pts) - n_un
    if not n_un or not n_ans:
        return {"threshold": None, "note": "dev split needs answerable and unanswerable questions"}
    best = (-1.0, None)
    for t in sorted({s for s, _ in pts}) + [float("inf")]:
        tpr = sum(1 for s, u in pts if u and s < t) / n_un          # unanswerable correctly declined
        tnr = sum(1 for s, u in pts if not u and s >= t) / n_ans    # answerable kept
        bal = (tpr + tnr) / 2
        if bal > best[0]:
            best = (bal, t)
    return {"threshold": best[1], "balanced_accuracy": best[0], "n_dev": len(pts)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Salesforce Buddy offline evaluation")
    ap.add_argument("--systems", default="S0,S1,S2,S3,S4", help="comma-separated, from: " + ", ".join(ALL_SYSTEMS))
    ap.add_argument("--ablations", action="store_true", help="also run the S4 ablations")
    ap.add_argument("--split", default="test", choices=["dev", "test", "all"])
    ap.add_argument("--limit", type=int, default=0, help="only the first N questions (for trial runs)")
    ap.add_argument("--retrieval-only", action="store_true", help="skip answer generation and judging")
    ap.add_argument("--embedder", default="bge-small", help="bge-small | minilm | e5-base | hashing (offline)")
    ap.add_argument("--reranker", default="bge-base", help="bge-base | minilm | none | overlap (offline)")
    ap.add_argument("--threshold", type=float, default=None, help="abstention threshold; default: tuned on dev")
    ap.add_argument("--generator-model", default=os.getenv("EVAL_GENERATOR_MODEL") or None,
                    help="default: CLAUDE_MODEL from backend/.env")
    ap.add_argument("--judge-model", default=os.getenv("EVAL_JUDGE_MODEL", "claude-opus-5-5"))
    ap.add_argument("--effort", default=os.getenv("EVAL_EFFORT", "low"))
    ap.add_argument("--out", default=None, help="output folder (default eval/results/<timestamp>)")
    args = ap.parse_args(argv)

    names = [s.strip() for s in args.systems.split(",") if s.strip()]
    if args.ablations:
        names += [a for a in ABLATIONS if a not in names]
    unknown = [n for n in names if n not in ALL_SYSTEMS]
    if unknown:
        ap.error(f"unknown systems: {unknown}")

    corpus = load_corpus()
    items_all = load_benchmark(corpus)
    items = items_all if args.split == "all" else [i for i in items_all if i["split"] == args.split]
    if args.limit:
        items = items[: args.limit]

    cfgs = [ALL_SYSTEMS[n] for n in names]
    needs_dense = any(c.retrieval in ("dense", "hybrid") for c in cfgs)
    needs_rerank = any(c.rerank for c in cfgs)
    embedder = make_embedder(args.embedder) if needs_dense else None
    reranker = make_reranker(args.reranker) if needs_rerank else None
    retriever = Retriever(corpus, embedder, reranker)

    threshold, tuning = args.threshold, None
    if threshold is None and any(c.abstain for c in cfgs):
        abst = next(c.name for c in cfgs if c.abstain)
        tuning = tune_threshold(retriever, [i for i in items_all if i["split"] == "dev"], abst)
        threshold = tuning["threshold"]
        print(f"Abstention threshold tuned on dev: {tuning}", file=sys.stderr)

    llm_call = None if args.retrieval_only else CachedLLM()
    out_dir = Path(args.out) if args.out else RESULTS_DIR / datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for cfg in cfgs:
        print(f"Running {cfg.name}: {cfg.description} ({len(items)} questions)", file=sys.stderr)
        for n, it in enumerate(items, 1):
            r = retriever.retrieve(cfg, it["question"], threshold=threshold)
            row = {"system": cfg.name, "id": it["id"], "type": it["type"], "split": it["split"],
                   "retrieval_s": r.seconds if cfg.retrieval != "none" else None,
                   "top_score": r.top_score, "retrieval_abstained": r.abstained,
                   "context_ids": [c.id for c in r.context], "expanded_ids": r.expanded}
            if cfg.retrieval != "none" and it["gold_sections"]:
                row.update(retrieval_scores(r.ranking, retriever.sections_of(cfg.chunking), it["gold_sections"]))
            if llm_call is not None:
                ctx = None if cfg.retrieval == "none" else r.context
                ans = answer(llm_call, it["question"], ctx, r.abstained, args.generator_model, args.effort)
                verdict = judge(llm_call, it, ans["text"], ctx, args.judge_model, args.effort)
                row.update(answer_scores(it, verdict, has_context=bool(ctx)))
                row.update({
                    "generation_s": ans.get("seconds"),
                    "input_tokens": ans.get("usage", {}).get("input_tokens"),
                    "output_tokens": ans.get("usage", {}).get("output_tokens"),
                    "answer": ans["text"], "judge_reason": verdict.get("reason"),
                    "claims": verdict.get("claims"),
                })
            rows.append(row)
            if n % 10 == 0:
                print(f"  {n}/{len(items)}", file=sys.stderr)

    warning = None
    if args.embedder in OFFLINE_STANDINS or args.reranker in OFFLINE_STANDINS:
        warning = ("Offline stand-in models were used (hashing embedder or overlap reranker). "
                   "These numbers only check that the harness runs; do not report them.")
    config = {
        "timestamp": datetime.now().isoformat(timespec="seconds"), "systems": names, "split": args.split,
        "n_questions": len(items), "embedder": args.embedder, "reranker": args.reranker,
        "threshold": threshold, "threshold_tuning": tuning,
        "generator_model": None if args.retrieval_only else (args.generator_model or os.getenv("CLAUDE_MODEL") or "claude-sonnet-5-5"),
        "judge_model": None if args.retrieval_only else args.judge_model, "effort": args.effort,
        "warning": warning,
    }
    summary = report.summarise(rows, names)
    sig = report.significance(rows, names)
    report.write_rows(rows, out_dir / "per_item.csv")
    report.write_rows([{k: v for k, v in e.items() if not k.endswith("_ci")} for e in summary], out_dir / "summary.csv")
    if sig:
        report.write_rows(sig, out_dir / "significance.csv")
    report.write_markdown(summary, sig, config, out_dir / "summary.md", report.by_question_type(rows, names))
    config["charts"] = report.charts(summary, out_dir)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    print(f"Results written to {out_dir}", file=sys.stderr)
    print((out_dir / "summary.md").read_text(encoding="utf-8"))
    return out_dir


if __name__ == "__main__":
    main()
