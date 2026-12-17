"""The compared systems (S0 to S4) and the S4 ablations, as retrieval configs.

All systems share the same corpus, the same generator model and the same
answer prompt, so differences in the results come from retrieval alone.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field, replace
from typing import Optional

from .ingest import Chunk, Corpus, fixed_chunks, structure_chunks
from .retrievers import BM25, DenseIndex, jira_expand, rrf


@dataclass(frozen=True)
class SystemConfig:
    name: str
    description: str
    retrieval: str = "none"          # none | bm25 | dense | hybrid
    chunking: str = "fixed"          # fixed (512 tokens) | structure (about 400 tokens)
    rerank: bool = False             # cross-encoder over the fused candidates
    jira_expand: bool = False        # C2
    abstain: bool = False            # C3
    candidates: int = 20             # retrieved per retriever before fusion / rerank
    top_n: int = 5                   # chunks passed to the generator


SYSTEMS = {
    "S0": SystemConfig("S0", "Claude with no retrieval"),
    "S1": SystemConfig("S1", "BM25 keyword search, fixed 512-token chunks", "bm25"),
    "S2": SystemConfig("S2", "Dense vector RAG, fixed 512-token chunks", "dense"),
    "S3": SystemConfig("S3", "Hybrid BM25 + dense with RRF, fixed 512-token chunks", "hybrid"),
    "S4": SystemConfig("S4", "Hybrid + cross-encoder rerank + structure-aware chunks + Jira expansion + abstention",
                       "hybrid", "structure", rerank=True, jira_expand=True, abstain=True),
}

S4 = SYSTEMS["S4"]
ABLATIONS = {
    "S4-no-rerank": replace(S4, name="S4-no-rerank", description="S4 without the reranker", rerank=False),
    "S4-fixed-chunks": replace(S4, name="S4-fixed-chunks", description="S4 with fixed 512-token chunks", chunking="fixed"),
    "S4-no-jira": replace(S4, name="S4-no-jira", description="S4 without Jira expansion", jira_expand=False),
    "S4-no-abstain": replace(S4, name="S4-no-abstain", description="S4 without abstention", abstain=False),
}
ALL_SYSTEMS = {**SYSTEMS, **ABLATIONS}


@dataclass
class RetrievalResult:
    ranking: list[str]               # chunk ids, best first (context first, then the rest)
    context: list[Chunk]             # chunks given to the generator
    top_score: Optional[float]       # score used for abstention
    abstained: bool = False
    seconds: float = 0.0
    expanded: list[str] = field(default_factory=list)


class Index:
    """Indexes for one chunking strategy, shared by every system that uses it."""

    def __init__(self, chunks: list[Chunk], embedder=None):
        self.chunks = chunks
        texts = [c.text for c in chunks]
        self.bm25 = BM25(texts)
        self.dense = DenseIndex(texts, embedder) if embedder is not None else None


class Retriever:
    def __init__(self, corpus: Corpus, embedder=None, reranker=None):
        self.corpus = corpus
        self.embedder = embedder
        self.reranker = reranker
        self._indexes: dict[str, Index] = {}

    def index(self, chunking: str, needs_dense: bool) -> Index:
        key = chunking
        if key not in self._indexes:
            chunks = structure_chunks(self.corpus) if chunking == "structure" else fixed_chunks(self.corpus)
            self._indexes[key] = Index(chunks, self.embedder if needs_dense else None)
        idx = self._indexes[key]
        if needs_dense and idx.dense is None:
            if self.embedder is None:
                raise ValueError("This system needs an embedder.")
            idx.dense = DenseIndex([c.text for c in idx.chunks], self.embedder)
        return idx

    def retrieve(self, cfg: SystemConfig, query: str, threshold: Optional[float] = None) -> RetrievalResult:
        start = time.perf_counter()
        if cfg.retrieval == "none":
            return RetrievalResult([], [], None, seconds=0.0)

        idx = self.index(cfg.chunking, cfg.retrieval in ("dense", "hybrid"))
        k = cfg.candidates
        if cfg.retrieval == "bm25":
            scored = idx.bm25.search(query, k)
        elif cfg.retrieval == "dense":
            scored = idx.dense.search(query, k)
        else:
            lex = [i for i, _ in idx.bm25.search(query, k)]
            vec = [i for i, _ in idx.dense.search(query, k)]
            scored = rrf([lex, vec])[:k]

        if cfg.rerank and self.reranker is not None and scored:
            cand = [i for i, _ in scored]
            rs = self.reranker.score(query, [idx.chunks[i].text for i in cand])
            scored = sorted(zip(cand, rs), key=lambda x: -x[1])

        order = [i for i, _ in scored]
        top_score = scored[0][1] if scored else None
        context_idx = order[: cfg.top_n]

        expanded: list[int] = []
        if cfg.jira_expand:
            expanded = jira_expand(query, [idx.chunks[i] for i in context_idx], self.corpus, idx.chunks)
            context_idx = context_idx + expanded

        ranking = context_idx + [i for i in order if i not in context_idx]
        abstained = bool(cfg.abstain and threshold is not None and (top_score is None or top_score < threshold))
        return RetrievalResult(
            ranking=[idx.chunks[i].id for i in ranking],
            context=[idx.chunks[i] for i in context_idx],
            top_score=top_score,
            abstained=abstained,
            seconds=time.perf_counter() - start,
            expanded=[idx.chunks[i].id for i in expanded],
        )

    def sections_of(self, chunking: str) -> dict[str, tuple]:
        """chunk id -> section ids, for scoring a ranking."""
        idx = self._indexes[chunking]
        return {c.id: c.section_ids for c in idx.chunks}
