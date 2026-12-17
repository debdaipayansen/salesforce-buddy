"""Answer generation and LLM-judge scoring, with an on-disk cache so reruns are free.

The cache key covers model, effort, system prompt and messages, so changing any
of them makes a fresh call. Delete eval/.cache/ to force new calls.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Optional

from app import llm
from app.prompts import ABSTAIN_REPLY, BUDDY_SYSTEM_PROMPT, RAG_SYSTEM_PROMPT, RAG_USER_TEMPLATE

from .ingest import Chunk

CACHE_DIR = Path(__file__).resolve().parent / ".cache"


class CachedLLM:
    def __init__(self, cache_dir: Optional[Path] = None, call=None):
        self.cache_dir = Path(cache_dir or os.getenv("EVAL_CACHE_DIR") or CACHE_DIR)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.call = call

    def __call__(self, messages, system_prompt=None, effort=None, model=None) -> dict:
        key = hashlib.sha256(json.dumps([model, effort, system_prompt, messages], sort_keys=True).encode()).hexdigest()
        path = self.cache_dir / f"{key}.json"
        if path.exists():
            out = json.loads(path.read_text(encoding="utf-8"))
            out["cached"] = True
            return out
        start = time.perf_counter()
        out = (self.call or llm.generate_with_usage)(messages, system_prompt=system_prompt, effort=effort, model=model)
        out = {"text": out["text"], "usage": out.get("usage", {}), "model": out.get("model", model),
               "seconds": time.perf_counter() - start}
        path.write_text(json.dumps(out), encoding="utf-8")
        out["cached"] = False
        return out


# ---------------------------------------------------------------- generation
def format_context(chunks: list[Chunk]) -> str:
    return "\n\n".join(f"[S{i}] {c.text}" for i, c in enumerate(chunks, 1))


def answer(llm_call: CachedLLM, question: str, context: Optional[list[Chunk]], abstained: bool = False,
           model: Optional[str] = None, effort: Optional[str] = None) -> dict:
    """context=None means no retrieval (S0). abstained=True returns the fixed abstention reply."""
    if abstained:
        closest = context[0].doc_id if context else "none"
        return {"text": ABSTAIN_REPLY.format(closest=closest), "usage": {}, "seconds": 0.0, "cached": False}
    if context is None:
        return llm_call([{"role": "user", "text": question}], system_prompt=BUDDY_SYSTEM_PROMPT,
                        effort=effort, model=model)
    user = RAG_USER_TEMPLATE.format(context=format_context(context), question=question)
    return llm_call([{"role": "user", "text": user}], system_prompt=RAG_SYSTEM_PROMPT, effort=effort, model=model)


# ---------------------------------------------------------------- judge
JUDGE_SYSTEM = """\
You are a strict evaluator of answers from an onboarding assistant for a Salesforce QA team.
You compare an answer with a reference (gold) answer and with the context passages the assistant
was given. Judge only what is written. Reply with one JSON object and nothing else."""

JUDGE_TEMPLATE = """\
Question:
{question}

Question type: {qtype}  (an "unanswerable" question has no answer in the project documents;
the right behaviour is to say so)

Reference answer:
{gold}

Context passages the assistant was given (may be empty):
{context}

Assistant's answer:
{answer}

Do the following and return JSON with exactly these keys:
- "abstained": true if the answer declines to answer or says the information is not available,
  false otherwise.
- "claims": split the answer into short factual claims (ignore greetings, advice to ask someone,
  and restatements of the question). For each give {{"claim": "...", "label": L}} where L is
  "supported" if a context passage states or directly implies it,
  "gold_only" if no passage supports it but the reference answer does,
  "contradicted" if a passage or the reference answer contradicts it,
  "unsupported" otherwise.
- "citations": for each passage id the answer cites, like S2, give {{"id": "S2", "supports": true or false}}
  saying whether that passage supports the sentence that cites it. Empty list if there are no citations.
- "correctness": an integer 1 to 5 for how well the answer matches the reference answer:
  5 complete and correct, 4 correct with a minor omission, 3 partly correct, 2 mostly wrong or
  missing the key point, 1 wrong or irrelevant. For an unanswerable question give 5 if the
  answer abstains and 1 if it gives an answer as if it knew.
- "reason": one sentence explaining the correctness score.
"""


def parse_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("judge returned no JSON")
    return json.loads(match.group(0))


def judge(llm_call: CachedLLM, item: dict, answer_text: str, context: Optional[list[Chunk]],
          model: Optional[str] = None, effort: Optional[str] = None) -> dict:
    prompt = JUDGE_TEMPLATE.format(
        question=item["question"], qtype=item["type"], gold=item["gold_answer"],
        context=format_context(context) if context else "(none)", answer=answer_text,
    )
    out = llm_call([{"role": "user", "text": prompt}], system_prompt=JUDGE_SYSTEM, effort=effort, model=model)
    try:
        verdict = parse_json(out["text"])
    except (ValueError, json.JSONDecodeError):
        verdict = {"error": "unparseable judge output", "raw": out["text"][:500]}
    verdict["judge_usage"] = out.get("usage", {})
    return verdict


def answer_scores(item: dict, verdict: dict, has_context: bool) -> dict:
    """Turn a judge verdict into per-item answer metrics. None = not applicable."""
    if "error" in verdict:
        return {"judge_error": True}
    abstained = bool(verdict.get("abstained"))
    claims = verdict.get("claims") or []
    labels = [c.get("label") for c in claims if isinstance(c, dict)]
    cites = [c for c in (verdict.get("citations") or []) if isinstance(c, dict)]
    unanswerable = item["type"] == "unanswerable"
    corr = verdict.get("correctness")
    corr = int(corr) if isinstance(corr, (int, float)) else None

    if unanswerable:
        correct = 1.0 if abstained else 0.0
    else:
        correct = 1.0 if (not abstained and corr is not None and corr >= 4) else 0.0
    return {
        "abstained": 1.0 if abstained else 0.0,
        "correctness": corr,
        "correct": correct,
        "faithfulness": (labels.count("supported") / len(labels))
        if (has_context and labels and not abstained) else None,
        "hallucination": (1.0 if any(l in ("unsupported", "contradicted") for l in labels) else 0.0)
        if not abstained else 0.0,
        "citation_accuracy": (sum(1 for c in cites if c.get("supports")) / len(cites)) if cites else None,
        "abstain_correct": (1.0 if abstained else 0.0) if unanswerable else None,
        "wrong_abstain": None if unanswerable else (1.0 if abstained else 0.0),
        "n_claims": len(labels),
    }
