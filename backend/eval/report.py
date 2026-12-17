"""Write the results: per-item CSV, summary CSV and Markdown tables with 95% CIs,
paired significance tests against S4, and (if matplotlib is installed) two charts."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from .metrics import KS, bootstrap_ci, mcnemar_exact, mean, wilcoxon_signed_rank

RETRIEVAL_COLS = ["p@1", "p@3", "p@5", "r@1", "r@3", "r@5", "r@10", "hit@5", "mrr", "ndcg@10"]
ANSWER_COLS = ["correct", "correctness", "faithfulness", "hallucination", "citation_accuracy",
               "abstain_correct", "wrong_abstain"]
LATENCY_COLS = ["retrieval_s", "generation_s", "input_tokens", "output_tokens"]
BINARY = {"correct", "hallucination", "abstain_correct", "wrong_abstain"}

# Reference palette, categorical slots 1-4 (validated light mode), text inks.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"


def _fmt(v, ci=None):
    if v is None:
        return "n/a"
    s = f"{v:.3f}"
    if ci and ci[0] is not None:
        s += f" [{ci[0]:.2f}, {ci[1]:.2f}]"
    return s


def write_rows(rows: list[dict], path: Path):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in r.items()})


def summarise(rows: list[dict], systems: list[str]) -> list[dict]:
    out = []
    for s in systems:
        rs = [r for r in rows if r["system"] == s]
        entry = {"system": s, "n": len(rs)}
        for col in RETRIEVAL_COLS + ANSWER_COLS + LATENCY_COLS:
            vals = [r.get(col) for r in rs]
            entry[col] = mean(vals)
            entry[col + "_n"] = sum(1 for v in vals if v is not None and v == v)
            entry[col + "_ci"] = bootstrap_ci(vals)
        for col in ("retrieval_s", "generation_s"):
            v = sorted(x for x in (r.get(col) for r in rs) if x is not None)
            entry[col + "_p50"] = v[len(v) // 2] if v else None
            entry[col + "_p95"] = v[min(len(v) - 1, int(0.95 * len(v)))] if v else None
        out.append(entry)
    return out


def _table(summary, cols, title):
    """n = questions with a value for the first column (retrieval metrics skip
    unanswerable questions, which have no gold sections)."""
    head = "| System | n | " + " | ".join(cols) + " |"
    sep = "|---|---|" + "---|" * len(cols)
    body = [f"| {e['system']} | {e.get(cols[0] + '_n', e['n'])} | "
            + " | ".join(_fmt(e.get(c), e.get(c + "_ci")) for c in cols) + " |"
            for e in summary if any(e.get(c) is not None for c in cols)]
    if not body:
        return ""
    return "\n".join([f"### {title}", "", head, sep] + body) + "\n"


def significance(rows, systems, reference="S4") -> list[dict]:
    if reference not in systems:
        return []
    by = {(r["system"], r["id"]): r for r in rows}
    ids = sorted({r["id"] for r in rows if r["system"] == reference})
    out = []
    for other in systems:
        if other == reference:
            continue
        for col in ("mrr", "r@5", "ndcg@10", "correctness", "faithfulness", "correct", "hallucination"):
            a = [by.get((reference, i), {}).get(col) for i in ids]
            b = [by.get((other, i), {}).get(col) for i in ids]
            if all(v is None for v in a) or all(v is None for v in b):
                continue
            test = mcnemar_exact(a, b) if col in BINARY else wilcoxon_signed_rank(a, b)
            out.append({"comparison": f"{reference} vs {other}", "metric": col,
                        "test": "McNemar (exact)" if col in BINARY else "Wilcoxon signed-rank",
                        "mean_ref": mean(a), "mean_other": mean(b), **test})
    return out


def write_markdown(summary, sig, config: dict, path: Path, by_type: list[dict]):
    parts = [
        "# Salesforce Buddy evaluation results", "",
        f"Run: {config.get('timestamp')}  |  split: {config.get('split')}  |  questions: {config.get('n_questions')}",
        f"Embedder: {config.get('embedder')}  |  reranker: {config.get('reranker')}  |  "
        f"generator: {config.get('generator_model')}  |  judge: {config.get('judge_model')}",
        f"Abstention threshold: {config.get('threshold')}", "",
        "Values are means with 95% bootstrap confidence intervals in brackets.", "",
    ]
    if config.get("warning"):
        parts += [f"> **Warning:** {config['warning']}", ""]
    parts.append(_table(summary, RETRIEVAL_COLS, "Retrieval"))
    parts.append(_table(summary, ANSWER_COLS, "Answers (LLM judge)"))
    lat = ["retrieval_s_p50", "retrieval_s_p95", "generation_s_p50", "generation_s_p95", "input_tokens", "output_tokens"]
    parts.append("### Latency and tokens\n\n| System | " + " | ".join(lat) + " |\n|---|" + "---|" * len(lat))
    for e in summary:
        if any(e.get(c) is not None for c in lat):
            parts.append(f"| {e['system']} | " + " | ".join(_fmt(e.get(c)) for c in lat) + " |")
    parts.append("")
    if by_type:
        cols = sorted({k for r in by_type for k in r} - {"system", "type", "n"})
        parts.append("### By question type\n\n| System | Type | n | " + " | ".join(cols) + " |\n|---|---|---|" + "---|" * len(cols))
        for r in by_type:
            parts.append(f"| {r['system']} | {r['type']} | {r['n']} | " + " | ".join(_fmt(r.get(c)) for c in cols) + " |")
        parts.append("")
    if sig:
        parts.append("### Paired significance tests\n\n| Comparison | Metric | Test | Mean S4 | Mean other | p |\n|---|---|---|---|---|---|")
        for s in sig:
            parts.append(f"| {s['comparison']} | {s['metric']} | {s['test']} | {_fmt(s['mean_ref'])} | "
                         f"{_fmt(s['mean_other'])} | {s['p']:.4f} |")
        parts.append("")
    path.write_text("\n".join(parts), encoding="utf-8")


def by_question_type(rows, systems):
    out = []
    for s in systems:
        for t in sorted({r["type"] for r in rows}):
            rs = [r for r in rows if r["system"] == s and r["type"] == t]
            if not rs:
                continue
            e = {"system": s, "type": t, "n": len(rs)}
            for col in ("r@5", "mrr", "correct", "hallucination"):
                v = mean(r.get(col) for r in rs)
                if v is not None:
                    e[col] = v
            out.append(e)
    return out


def charts(summary, out_dir: Path) -> list[str]:
    """Static PNGs for the report. Skipped quietly when matplotlib is missing."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return []
    made = []
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TEXT2,
                         "xtick.color": TEXT2, "ytick.color": TEXT2, "text.color": TEXT})

    # 1. Recall@K curve per retrieval system. Lines often converge at high K, so a legend
    #    rather than end labels (which would collide).
    ret = [e for e in summary if e.get("r@1") is not None][:4]
    if ret:
        fig, ax = plt.subplots(figsize=(6.4, 4))
        for i, e in enumerate(ret):
            ys = [e[f"r@{k}"] for k in KS]
            ax.plot(KS, ys, color=SERIES[i], lw=2, marker="o", ms=5, label=e["system"])
        ax.set_xticks(KS)
        ax.set_xlabel("K (chunks retrieved)")
        ax.set_ylabel("Recall@K")
        ax.set_ylim(0, 1.02)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, loc="lower right")
        ax.set_title("Recall@K by system", loc="left", color=TEXT)
        fig.tight_layout()
        fig.savefig(out_dir / "recall_at_k.png", dpi=160)
        plt.close(fig)
        made.append("recall_at_k.png")

    # 2. Answer metrics: one small panel per metric, one bar per system (single hue).
    metrics = [m for m in ("correct", "faithfulness", "hallucination") if any(e.get(m) is not None for e in summary)]
    if metrics:
        fig, axes = plt.subplots(1, len(metrics), figsize=(3.2 * len(metrics), 3.4), sharey=True)
        axes = axes if len(metrics) > 1 else [axes]
        names = {"correct": "Correct (share)", "faithfulness": "Faithfulness", "hallucination": "Hallucination rate"}
        for ax, m in zip(axes, metrics):
            es = [e for e in summary if e.get(m) is not None]
            xs = range(len(es))
            vals = [e[m] for e in es]
            lo = [v - (e[m + "_ci"][0] or v) for v, e in zip(vals, es)]
            hi = [(e[m + "_ci"][1] or v) - v for v, e in zip(vals, es)]
            ax.bar(xs, vals, color=SERIES[0], width=0.6, yerr=[lo, hi], ecolor=TEXT2, capsize=3)
            ax.set_xticks(list(xs), [e["system"] for e in es])
            ax.set_ylim(0, 1.05)
            ax.grid(axis="y", color=GRID, lw=0.8)
            ax.set_axisbelow(True)
            ax.spines[["top", "right"]].set_visible(False)
            ax.set_title(names[m], loc="left", color=TEXT)
        fig.tight_layout()
        fig.savefig(out_dir / "answer_metrics.png", dpi=160)
        plt.close(fig)
        made.append("answer_metrics.png")
    return made
