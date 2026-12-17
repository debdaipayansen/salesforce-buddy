"""Retrieval building blocks: BM25, dense vectors, Reciprocal Rank Fusion,
cross-encoder reranking and Jira-aware context expansion."""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter

import numpy as np

from .ingest import ISSUE_KEY_RE, Chunk, Corpus

TOKEN_RE = re.compile(r"[a-z0-9_]+(?:-[0-9]+)?")
STOPWORDS = set(
    "a an and are as at be by can do does for from has have how i in is it its me my of on or "
    "our should so that the their them then there these this to was we what when where which "
    "who why will with you your".split()
)


def tokenize(text: str) -> list[str]:
    """Lower-case word tokens. Keeps API names (policy_number__c) and issue keys (hel-101) whole."""
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS]


# ---------------------------------------------------------------- BM25
class BM25:
    """Okapi BM25 (Robertson and Zaragoza 2009). Plain Python, no dependency."""

    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [Counter(tokenize(t)) for t in texts]
        self.lens = [sum(d.values()) for d in self.docs]
        self.avgdl = (sum(self.lens) / len(self.lens)) if self.lens else 0.0
        df = Counter(term for d in self.docs for term in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: str) -> list[float]:
        q = tokenize(query)
        out = []
        for d, dl in zip(self.docs, self.lens):
            s = 0.0
            for t in q:
                tf = d.get(t)
                if tf:
                    s += self.idf[t] * tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * dl / self.avgdl))
            out.append(s)
        return out

    def search(self, query: str, k: int) -> list[tuple[int, float]]:
        sc = self.scores(query)
        order = sorted(range(len(sc)), key=lambda i: -sc[i])
        return [(i, sc[i]) for i in order[:k] if sc[i] > 0]


# ---------------------------------------------------------------- embedders
class SentenceTransformerEmbedder:
    """Local embedding model through the sentence-transformers library."""

    PRESETS = {
        # name: (model id, prefix added to queries)
        "bge-small": ("BAAI/bge-small-en-v1.5", "Represent this sentence for searching relevant passages: "),
        "minilm": ("sentence-transformers/all-MiniLM-L6-v2", ""),
        "e5-base": ("intfloat/e5-base-v2", "query: "),
    }

    def __init__(self, name: str = "bge-small"):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:  # pragma: no cover - depends on optional install
            raise SystemExit(
                "Dense retrieval needs sentence-transformers: pip install -r requirements-eval.txt "
                "(or use --embedder hashing for a quick offline smoke test)."
            ) from exc
        model_id, self.query_prefix = self.PRESETS.get(name, (name, ""))
        self.doc_prefix = "passage: " if name == "e5-base" else ""
        self.name = name
        self.model = SentenceTransformer(model_id)

    def embed_docs(self, texts: list[str]) -> np.ndarray:
        return self.model.encode([self.doc_prefix + t for t in texts], normalize_embeddings=True,
                                 batch_size=32, show_progress_bar=False)

    def embed_query(self, text: str) -> np.ndarray:
        return self.model.encode([self.query_prefix + text], normalize_embeddings=True)[0]


class HashingEmbedder:
    """Offline stand-in for a dense model: hashed unigram + bigram counts.
    It is lexical, NOT semantic, so never report its numbers as dense retrieval.
    It exists so the harness and tests run without downloading a model."""

    name = "hashing"

    def __init__(self, dim: int = 2048):
        self.dim = dim

    def _vec(self, text: str) -> np.ndarray:
        toks = tokenize(text)
        v = np.zeros(self.dim, dtype=np.float32)
        for t in toks + [a + " " + b for a, b in zip(toks, toks[1:])]:
            h = int(hashlib.md5(t.encode()).hexdigest()[:8], 16)
            v[h % self.dim] += 1.0
        v = np.log1p(v)
        n = np.linalg.norm(v)
        return v / n if n else v

    def embed_docs(self, texts):
        return np.stack([self._vec(t) for t in texts]) if texts else np.zeros((0, self.dim))

    def embed_query(self, text):
        return self._vec(text)


def make_embedder(name: str):
    return HashingEmbedder() if name == "hashing" else SentenceTransformerEmbedder(name)


class DenseIndex:
    def __init__(self, texts: list[str], embedder):
        self.embedder = embedder
        self.matrix = embedder.embed_docs(texts)

    def search(self, query: str, k: int) -> list[tuple[int, float]]:
        if not len(self.matrix):
            return []
        sims = self.matrix @ self.embedder.embed_query(query)
        order = np.argsort(-sims)[:k]
        return [(int(i), float(sims[i])) for i in order]


# ---------------------------------------------------------------- fusion and rerank
def rrf(rankings: list[list[int]], k: int = 60) -> list[tuple[int, float]]:
    """Reciprocal Rank Fusion (Cormack et al. 2009): score = sum 1 / (k + rank)."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, idx in enumerate(ranking, 1):
            scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda x: -x[1])


class CrossEncoderReranker:
    PRESETS = {
        "bge-base": "BAAI/bge-reranker-base",
        "minilm": "cross-encoder/ms-marco-MiniLM-L-6-v2",
    }

    def __init__(self, name: str = "bge-base"):
        try:
            from sentence_transformers import CrossEncoder
        except ImportError as exc:  # pragma: no cover
            raise SystemExit("Reranking needs sentence-transformers: pip install -r requirements-eval.txt "
                             "(or use --reranker none).") from exc
        self.name = name
        self.model = CrossEncoder(self.PRESETS.get(name, name))

    def score(self, query: str, texts: list[str]) -> list[float]:
        if not texts:
            return []
        return [float(s) for s in self.model.predict([(query, t) for t in texts])]


class LexicalOverlapReranker:
    """Offline stand-in for a cross-encoder (share of query terms found in the chunk).
    For smoke tests only; do not report as a reranker result."""

    name = "overlap"

    def score(self, query: str, texts: list[str]) -> list[float]:
        q = set(tokenize(query))
        return [len(q & set(tokenize(t))) / len(q) if q else 0.0 for t in texts]


def make_reranker(name: str):
    if name in ("none", "", None):
        return None
    return LexicalOverlapReranker() if name == "overlap" else CrossEncoderReranker(name)


# ---------------------------------------------------------------- Jira expansion (C2)
def jira_expand(query: str, top_chunks: list[Chunk], corpus: Corpus, chunks: list[Chunk],
                max_extra: int = 6) -> list[int]:
    """Indices of extra chunks to add to the context: for every story key named in
    the question or in the retrieved chunks, add the story, its acceptance
    criteria, its linked test cases and the stories it links to."""
    keys: list[str] = list(dict.fromkeys(ISSUE_KEY_RE.findall(query.upper())))
    for c in top_chunks:
        keys += [k for k in c.issue_keys if k not in keys]
    stories = [k for k in keys if k in corpus.story_links or k in corpus.story_tests]
    wanted: list[str] = []
    for k in stories:
        wanted += [f"{k}#story", f"{k}#ac"]
        wanted += [f"{t}#case" for t in corpus.story_tests.get(k, [])]
    for k in stories:
        wanted += [f"{l}#story" for l in corpus.story_links.get(k, [])]
    have = {sid for c in top_chunks for sid in c.section_ids}
    by_section: dict[str, int] = {}
    for i, c in enumerate(chunks):
        for sid in c.section_ids:
            by_section.setdefault(sid, i)
    extra: list[int] = []
    for sid in dict.fromkeys(wanted):
        if sid in have or sid not in by_section:
            continue
        idx = by_section[sid]
        if idx not in extra:
            extra.append(idx)
        if len(extra) >= max_extra:
            break
    return extra
