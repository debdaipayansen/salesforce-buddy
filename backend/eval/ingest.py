"""Load the corpus into sections, and cut sections into chunks.

A *section* is the unit that gold labels point at: one heading of a Markdown
document ("environments#helios-qa"), one part of a Jira story ("HEL-101#ac"),
or one test case ("TC-201#case"). Labelling at section level keeps the
benchmark valid whatever chunking strategy is being tested: a chunk counts as
relevant when it overlaps any gold section.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

CORPUS_DIR = Path(__file__).resolve().parent / "corpus"

ISSUE_KEY_RE = re.compile(r"\b([A-Z][A-Z0-9]{1,9}-\d{1,6})\b")


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def estimate_tokens(text: str) -> int:
    """Rough token count (about 0.75 words per token for English)."""
    return int(len(text.split()) / 0.75) + 1


@dataclass(frozen=True)
class Section:
    id: str                 # "doc_id#heading-slug"
    doc_id: str
    doc_title: str
    heading: str
    text: str
    tier: str               # public | project | jira
    issue_keys: tuple = ()  # Jira keys this section belongs to or mentions


@dataclass(frozen=True)
class Chunk:
    id: str
    doc_id: str
    text: str               # text that is indexed and shown to the LLM
    section_ids: tuple      # every section this chunk overlaps
    issue_keys: tuple = ()


@dataclass
class Corpus:
    sections: list[Section]
    # Jira link graph: story key -> linked story keys, story key -> test case keys
    story_links: dict[str, list[str]] = field(default_factory=dict)
    story_tests: dict[str, list[str]] = field(default_factory=dict)

    @property
    def section_ids(self) -> set[str]:
        return {s.id for s in self.sections}

    def docs(self) -> dict[str, list[Section]]:
        out: dict[str, list[Section]] = {}
        for s in self.sections:
            out.setdefault(s.doc_id, []).append(s)
        return out


# ---------------------------------------------------------------- loading
def _parse_markdown(path: Path, tier: str) -> list[Section]:
    doc_id = path.stem
    title, heading, buf, out = doc_id, None, [], []

    def flush():
        if heading and " ".join(buf).strip():
            text = " ".join(" ".join(buf).split())
            keys = tuple(sorted(set(ISSUE_KEY_RE.findall(text))))
            out.append(Section(f"{doc_id}#{slugify(heading)}", doc_id, title, heading, text, tier, keys))

    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            flush()
            heading, buf = line[3:].strip(), []
        else:
            buf.append(line)
    flush()
    return out


def _load_jira(path: Path) -> tuple[list[Section], dict, dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    sections, links, tests = [], {}, {}
    for st in data.get("stories", []):
        key, title = st["key"], f"{st['key']} {st['summary']}"
        sections.append(Section(f"{key}#story", key, title, "Story",
                                f"{st['summary']}. {st['description']}", "jira", (key,)))
        ac = " ".join(f"({i}) {c}" for i, c in enumerate(st.get("acceptance_criteria", []), 1))
        if ac:
            sections.append(Section(f"{key}#ac", key, title, "Acceptance criteria",
                                    f"Acceptance criteria for {key}: {ac}", "jira", (key,)))
        links[key] = list(st.get("links", []))
        tests.setdefault(key, [])
    for tc in data.get("test_cases", []):
        key, story = tc["key"], tc["covers"]
        sections.append(Section(f"{key}#case", key, f"{key} {tc['summary']}", "Test case",
                                f"Test case {key} covers {story}: {tc['summary']}. {tc['steps']}",
                                "jira", (key, story)))
        tests.setdefault(story, []).append(key)
    # links are symmetric for expansion purposes
    for k, vs in list(links.items()):
        for v in vs:
            links.setdefault(v, [])
            if k not in links[v]:
                links[v].append(k)
    return sections, links, tests


def load_corpus(corpus_dir: Path = CORPUS_DIR) -> Corpus:
    sections: list[Section] = []
    for tier in ("public", "project"):
        for path in sorted((corpus_dir / tier).glob("*.md")):
            sections.extend(_parse_markdown(path, tier))
    links, tests = {}, {}
    for path in sorted((corpus_dir / "jira").glob("*.json")):
        s, l, t = _load_jira(path)
        sections.extend(s)
        links.update(l)
        tests.update(t)
    ids = [s.id for s in sections]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"Duplicate section ids in corpus: {sorted(dupes)}")
    return Corpus(sections, links, tests)


# ---------------------------------------------------------------- chunking
def _sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", text) if s]


def structure_chunks(corpus: Corpus, max_tokens: int = 400, overlap: float = 0.12) -> list[Chunk]:
    """Structure-aware chunking: never cross a heading, keep each Jira item whole,
    prefix every chunk with its document title and heading, and split only
    sections longer than max_tokens (on sentence boundaries, with overlap)."""
    chunks = []
    for s in corpus.sections:
        header = f"{s.doc_title} > {s.heading}: "
        if estimate_tokens(s.text) <= max_tokens or s.tier == "jira":
            chunks.append(Chunk(f"{s.id}#0", s.doc_id, header + s.text, (s.id,), s.issue_keys))
            continue
        sents, part, n = _sentences(s.text), [], 0
        keep = max(1, int(len(sents) * overlap))
        for sent in sents:
            if part and estimate_tokens(" ".join(part + [sent])) > max_tokens:
                chunks.append(Chunk(f"{s.id}#{n}", s.doc_id, header + " ".join(part), (s.id,), s.issue_keys))
                n, part = n + 1, part[-keep:]
            part.append(sent)
        if part:
            chunks.append(Chunk(f"{s.id}#{n}", s.doc_id, header + " ".join(part), (s.id,), s.issue_keys))
    return chunks


def fixed_chunks(corpus: Corpus, size_tokens: int = 512, overlap: float = 0.0) -> list[Chunk]:
    """Textbook fixed-size chunking: run each document's text together and cut
    every size_tokens (approximated in words), ignoring headings."""
    size_words = max(20, int(size_tokens * 0.75))
    step = max(1, int(size_words * (1 - overlap)))
    chunks = []
    for doc_id, secs in corpus.docs().items():
        words, owner = [], []
        for s in secs:
            w = s.text.split()
            words += w
            owner += [s] * len(w)
        for n, start in enumerate(range(0, len(words), step)):
            end = min(start + size_words, len(words))
            span = owner[start:end]
            sec_ids = tuple(dict.fromkeys(s.id for s in span))
            keys = tuple(sorted({k for s in span for k in s.issue_keys}))
            chunks.append(Chunk(f"{doc_id}#fixed{n}", doc_id, " ".join(words[start:end]), sec_ids, keys))
            if end == len(words):
                break
    return chunks
