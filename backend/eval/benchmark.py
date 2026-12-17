"""Load and validate the benchmark (eval/benchmark/questions.jsonl).

One JSON object per line:
  id             unique id, e.g. "con-001"
  question       the question as a new joiner would ask it
  type           concept | process | jira | multihop | unanswerable
  gold_answer    the reference answer (short, factual)
  gold_sections  section ids that contain the answer (empty for unanswerable)
  split          dev (used for tuning) | test (reported)
  difficulty     easy | medium | hard
  status         draft (not yet reviewed) | reviewed
  annotator      who wrote or last reviewed the item
"""
from __future__ import annotations

import json
from pathlib import Path

from .ingest import Corpus

BENCHMARK = Path(__file__).resolve().parent / "benchmark" / "questions.jsonl"
TYPES = {"concept", "process", "jira", "multihop", "unanswerable"}
REQUIRED = ("id", "question", "type", "gold_answer", "gold_sections", "split")


def load_benchmark(corpus: Corpus, path: Path = BENCHMARK) -> list[dict]:
    items, errors, seen = [], [], set()
    known = corpus.section_ids
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        it = json.loads(line)
        where = f"{path.name} line {n} ({it.get('id')})"
        missing = [k for k in REQUIRED if k not in it]
        if missing:
            errors.append(f"{where}: missing {missing}")
            continue
        if it["id"] in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(it["id"])
        if it["type"] not in TYPES:
            errors.append(f"{where}: unknown type {it['type']}")
        if it["split"] not in ("dev", "test"):
            errors.append(f"{where}: split must be dev or test")
        bad = [s for s in it["gold_sections"] if s not in known]
        if bad:
            errors.append(f"{where}: unknown gold sections {bad}")
        if (it["type"] == "unanswerable") != (not it["gold_sections"]):
            errors.append(f"{where}: unanswerable items, and only they, have no gold sections")
        items.append(it)
    if errors:
        raise ValueError("Benchmark problems:\n  " + "\n  ".join(errors))
    return items


def main():
    from collections import Counter

    from .ingest import load_corpus

    corpus = load_corpus()
    items = load_benchmark(corpus)
    print(f"{len(items)} questions OK. Corpus: {len(corpus.sections)} sections.")
    print("By type: ", dict(Counter(i["type"] for i in items)))
    print("By split:", dict(Counter(i["split"] for i in items)))
    print("By status:", dict(Counter(i.get("status", "draft") for i in items)))


if __name__ == "__main__":
    main()
