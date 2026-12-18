"""Retrieval metrics, confidence intervals and paired significance tests.

Relevance is binary: a retrieved chunk is relevant when it overlaps at least one
gold section of the question. Recall counts distinct gold sections covered.
"""
from __future__ import annotations

import math
import random
from typing import Iterable, Optional, Sequence

KS = (1, 3, 5, 10)


def _rel(ranking: Sequence[str], sections: dict, gold: set) -> list[set]:
    """For each ranked chunk, the gold sections it covers (empty set = not relevant)."""
    return [set(sections.get(cid, ())) & gold for cid in ranking]


def precision_at_k(ranking, sections, gold, k) -> float:
    rel = _rel(ranking[:k], sections, gold)
    return sum(1 for r in rel if r) / k


def recall_at_k(ranking, sections, gold, k) -> float:
    if not gold:
        return float("nan")
    covered = set().union(*_rel(ranking[:k], sections, gold)) if ranking else set()
    return len(covered) / len(gold)


def hit_at_k(ranking, sections, gold, k) -> float:
    return 1.0 if any(_rel(ranking[:k], sections, gold)) else 0.0


def reciprocal_rank(ranking, sections, gold) -> float:
    for i, r in enumerate(_rel(ranking, sections, gold), 1):
        if r:
            return 1.0 / i
    return 0.0


def ndcg_at_k(ranking, sections, gold, k=10) -> float:
    """Binary nDCG over gold sections: a chunk gains 1 only if it covers a gold section
    that no higher-ranked chunk has covered, so several chunks cut from one section are
    credited once and the score stays within [0, 1] for every chunking strategy."""
    seen: set = set()
    rel = []
    for r in _rel(ranking[:k], sections, gold):
        new = r - seen
        rel.append(1.0 if new else 0.0)
        seen |= r
    dcg = sum(g / math.log2(i + 1) for i, g in enumerate(rel, 1))
    ideal = sum(1.0 / math.log2(i + 1) for i in range(1, min(len(gold), k) + 1))
    return dcg / ideal if ideal else float("nan")


def retrieval_scores(ranking, sections, gold: Iterable[str]) -> dict:
    gold = set(gold)
    out = {"mrr": reciprocal_rank(ranking, sections, gold), "ndcg@10": ndcg_at_k(ranking, sections, gold, 10)}
    for k in KS:
        out[f"p@{k}"] = precision_at_k(ranking, sections, gold, k)
        out[f"r@{k}"] = recall_at_k(ranking, sections, gold, k)
        out[f"hit@{k}"] = hit_at_k(ranking, sections, gold, k)
    return out


# ---------------------------------------------------------------- statistics
def clean(values: Iterable) -> list[float]:
    return [float(v) for v in values if v is not None and not (isinstance(v, float) and math.isnan(v))]


def mean(values) -> Optional[float]:
    v = clean(values)
    return sum(v) / len(v) if v else None


def bootstrap_ci(values, n_boot: int = 2000, alpha: float = 0.05, seed: int = 13) -> tuple:
    """Percentile bootstrap confidence interval of the mean."""
    v = clean(values)
    if not v:
        return (None, None)
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(v, k=len(v))) / len(v) for _ in range(n_boot))
    lo = means[int((alpha / 2) * n_boot)]
    hi = means[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]
    return (lo, hi)


def _norm_sf(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2))


def wilcoxon_signed_rank(x: Sequence, y: Sequence) -> dict:
    """Paired Wilcoxon signed-rank test, two-sided, normal approximation with tie
    and continuity correction (fine for 20 or more non-zero pairs; scipy.stats.wilcoxon
    gives the exact test for small samples)."""
    d = [a - b for a, b in zip(x, y) if a is not None and b is not None
         and not (isinstance(a, float) and math.isnan(a)) and not (isinstance(b, float) and math.isnan(b))]
    d = [v for v in d if v != 0]
    n = len(d)
    if n == 0:
        return {"n": 0, "w": 0.0, "p": 1.0}
    order = sorted(range(n), key=lambda i: abs(d[i]))
    ranks = [0.0] * n
    i, tie_term = 0, 0.0
    while i < n:
        j = i
        while j + 1 < n and abs(d[order[j + 1]]) == abs(d[order[i]]):
            j += 1
        r = (i + j) / 2 + 1
        for t in range(i, j + 1):
            ranks[order[t]] = r
        size = j - i + 1
        tie_term += size ** 3 - size
        i = j + 1
    w_plus = sum(r for r, v in zip(ranks, d) if v > 0)
    mu = n * (n + 1) / 4
    sigma = math.sqrt(n * (n + 1) * (2 * n + 1) / 24 - tie_term / 48)
    if sigma == 0:
        return {"n": n, "w": w_plus, "p": 1.0}
    z = (abs(w_plus - mu) - 0.5) / sigma
    return {"n": n, "w": w_plus, "p": min(1.0, 2 * _norm_sf(max(z, 0.0)))}


def mcnemar_exact(x: Sequence, y: Sequence) -> dict:
    """Exact McNemar test on paired binary outcomes (1 = correct)."""
    b = sum(1 for a, c in zip(x, y) if a is not None and c is not None and a and not c)
    c = sum(1 for a, cc in zip(x, y) if a is not None and cc is not None and not a and cc)
    n = b + c
    if n == 0:
        return {"b": b, "c": c, "p": 1.0}
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return {"b": b, "c": c, "p": min(1.0, 2 * p)}
