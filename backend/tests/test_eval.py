"""Tests for the offline evaluation harness (eval/). No network, no model downloads:
the dense model and reranker are replaced by the offline stand-ins and the LLM is mocked."""
import csv
import json
import math

import pytest

pytest.importorskip("numpy", reason="install requirements-eval.txt to test the evaluation harness")

from app import llm
from eval import metrics
from eval.benchmark import load_benchmark
from eval.ingest import fixed_chunks, load_corpus, structure_chunks
from eval.llm_calls import answer_scores, parse_json
from eval.retrievers import BM25, HashingEmbedder, jira_expand, rrf, tokenize
from eval.run import main, tune_threshold
from eval.systems import SYSTEMS, Retriever
from eval.retrievers import LexicalOverlapReranker


@pytest.fixture(scope="module")
def corpus():
    return load_corpus()


# ---------- corpus and chunking
def test_corpus_loads_sections_and_jira_links(corpus):
    ids = corpus.section_ids
    assert "sandboxes#refresh-intervals" in ids
    assert "HEL-101#ac" in ids and "TC-201#case" in ids
    assert "TC-205" in corpus.story_tests["HEL-101"]
    assert "HEL-101" in corpus.story_links["HEL-104"]  # links are made symmetric


def test_structure_chunks_never_cross_sections(corpus):
    chunks = structure_chunks(corpus)
    assert all(len(c.section_ids) == 1 for c in chunks)
    assert {c.section_ids[0] for c in chunks} == corpus.section_ids
    assert chunks[0].text.startswith(corpus.sections[0].doc_title)


def test_fixed_chunks_track_every_overlapped_section(corpus):
    chunks = fixed_chunks(corpus, size_tokens=64)
    covered = {s for c in chunks for s in c.section_ids}
    assert covered == corpus.section_ids
    assert any(len(c.section_ids) > 1 for c in chunks)


def test_benchmark_is_valid(corpus):
    items = load_benchmark(corpus)
    assert len(items) >= 50
    assert {i["type"] for i in items} == {"concept", "process", "jira", "multihop", "unanswerable"}
    assert {i["split"] for i in items} == {"dev", "test"}


def test_benchmark_rejects_unknown_gold_section(corpus, tmp_path):
    bad = tmp_path / "q.jsonl"
    bad.write_text(json.dumps({"id": "x", "question": "q", "type": "concept", "gold_answer": "a",
                               "gold_sections": ["nope#missing"], "split": "dev"}) + "\n")
    with pytest.raises(ValueError, match="unknown gold sections"):
        load_benchmark(corpus, bad)


# ---------- retrieval
def test_tokenize_keeps_api_names_and_issue_keys():
    toks = tokenize("What does Policy_Number__c do in HEL-102?")
    assert "policy_number__c" in toks and "hel-102" in toks and "what" not in toks


def test_bm25_ranks_exact_term_first():
    bm = BM25(["sandbox refresh every 29 days", "validation rule blocks save", "data loader bulk"])
    assert bm.search("how often refresh a sandbox", 3)[0][0] == 0


def test_rrf_rewards_agreement():
    fused = rrf([[1, 2, 3], [2, 1, 4]])
    assert {fused[0][0], fused[1][0]} == {1, 2}
    assert fused[0][1] == pytest.approx(1 / 61 + 1 / 62)


def test_jira_expansion_adds_story_and_test_cases(corpus):
    chunks = structure_chunks(corpus)
    extra = jira_expand("What must be tested for hel-102?", [], corpus, chunks, max_extra=10)
    got = {chunks[i].section_ids[0] for i in extra}
    assert {"HEL-102#story", "HEL-102#ac", "TC-211#case", "TC-212#case"} <= got


def test_systems_retrieve_gold_for_easy_question(corpus):
    r = Retriever(corpus, HashingEmbedder(), LexicalOverlapReranker())
    for name in ("S1", "S2", "S3", "S4"):
        res = r.retrieve(SYSTEMS[name], "How often can a full sandbox be refreshed?")
        secs = r.sections_of(SYSTEMS[name].chunking)
        assert metrics.hit_at_k(res.ranking, secs, {"sandboxes#refresh-intervals"}, 5) == 1.0, name
    assert r.retrieve(SYSTEMS["S0"], "anything").context == []


def test_abstention_uses_threshold(corpus):
    r = Retriever(corpus, HashingEmbedder(), LexicalOverlapReranker())
    assert r.retrieve(SYSTEMS["S4"], "office wifi password", threshold=2.0).abstained
    assert not r.retrieve(SYSTEMS["S4"], "office wifi password", threshold=None).abstained


def test_threshold_tuning_returns_a_value(corpus):
    r = Retriever(corpus, HashingEmbedder(), LexicalOverlapReranker())
    dev = [i for i in load_benchmark(corpus) if i["split"] == "dev"]
    out = tune_threshold(r, dev)
    assert out["threshold"] is not None and 0 <= out["balanced_accuracy"] <= 1


# ---------- metrics
SECS = {"a": ("g1",), "b": ("x",), "c": ("g2",), "d": ("g1", "g2")}


def test_ranking_metrics():
    ranking = ["b", "a", "c"]
    gold = {"g1", "g2"}
    assert metrics.precision_at_k(ranking, SECS, gold, 3) == pytest.approx(2 / 3)
    assert metrics.recall_at_k(ranking, SECS, gold, 2) == 0.5
    assert metrics.recall_at_k(ranking, SECS, gold, 3) == 1.0
    assert metrics.reciprocal_rank(ranking, SECS, gold) == 0.5
    assert metrics.hit_at_k(ranking, SECS, gold, 1) == 0.0
    ideal = 1 + 1 / math.log2(3)
    assert metrics.ndcg_at_k(ranking, SECS, gold, 10) == pytest.approx((1 / math.log2(3) + 1 / 2) / ideal)
    assert metrics.recall_at_k(["d"], SECS, gold, 1) == 1.0  # one chunk can cover two sections


def test_bootstrap_ci_brackets_mean():
    lo, hi = metrics.bootstrap_ci([0, 1] * 50)
    assert lo < 0.5 < hi


def test_wilcoxon_detects_consistent_difference():
    x = [0.9 + i * 0.001 for i in range(30)]
    y = [0.5 + i * 0.002 for i in range(30)]
    assert metrics.wilcoxon_signed_rank(x, y)["p"] < 0.001
    assert metrics.wilcoxon_signed_rank(x, x)["p"] == 1.0


def test_mcnemar_exact_matches_binomial():
    # 8 discordant pairs all favouring x: p = 2 * 0.5**8
    x = [1] * 8 + [1] * 5
    y = [0] * 8 + [1] * 5
    assert metrics.mcnemar_exact(x, y)["p"] == pytest.approx(2 * 0.5 ** 8)


# ---------- judge parsing and answer metrics
def test_answer_scores_for_answerable_and_unanswerable():
    item = {"type": "concept"}
    verdict = {"abstained": False, "correctness": 5,
               "claims": [{"label": "supported"}, {"label": "unsupported"}],
               "citations": [{"id": "S1", "supports": True}, {"id": "S2", "supports": False}]}
    s = answer_scores(item, verdict, has_context=True)
    assert s["correct"] == 1.0 and s["faithfulness"] == 0.5 and s["hallucination"] == 1.0
    assert s["citation_accuracy"] == 0.5 and s["wrong_abstain"] == 0.0 and s["abstain_correct"] is None

    s = answer_scores({"type": "unanswerable"}, {"abstained": True, "correctness": 5, "claims": []}, True)
    assert s["correct"] == 1.0 and s["abstain_correct"] == 1.0 and s["hallucination"] == 0.0
    assert answer_scores(item, {"error": "x"}, True) == {"judge_error": True}


def test_parse_json_tolerates_surrounding_text():
    assert parse_json('Here you go:\n{"abstained": false}\n') == {"abstained": False}


# ---------- end to end with a fake LLM
def test_full_run_with_mocked_llm(monkeypatch, tmp_path):
    calls = []

    def fake(messages, system_prompt=None, effort=None, model=None):
        calls.append(model)
        if "strict evaluator" in (system_prompt or ""):
            return {"text": json.dumps({"abstained": False, "correctness": 4,
                                        "claims": [{"claim": "c", "label": "supported"}],
                                        "citations": [], "reason": "ok"}),
                    "usage": {"input_tokens": 10, "output_tokens": 5}}
        return {"text": "An answer [S1].", "usage": {"input_tokens": 100, "output_tokens": 20}}

    monkeypatch.setattr(llm, "generate_with_usage", fake)
    monkeypatch.setenv("EVAL_CACHE_DIR", str(tmp_path / "cache"))
    out = main(["--embedder", "hashing", "--reranker", "overlap", "--split", "dev", "--limit", "6",
                "--judge-model", "judge-x", "--out", str(tmp_path / "res")])
    assert (out / "summary.md").exists() and (out / "per_item.csv").exists()
    rows = list(csv.DictReader((out / "per_item.csv").open()))
    assert len(rows) == 5 * 6
    assert "judge-x" in calls
    summary = (out / "summary.md").read_text()
    assert "Answers (LLM judge)" in summary and "do not report them" in summary

    n_calls = len(calls)  # a second run is served from the cache
    main(["--embedder", "hashing", "--reranker", "overlap", "--split", "dev", "--limit", "6",
          "--judge-model", "judge-x", "--out", str(tmp_path / "res2")])
    assert len(calls) == n_calls


def test_ndcg_credits_each_gold_section_once():
    from eval.metrics import ndcg_at_k
    # two chunks cut from the same gold section must not push nDCG above 1
    sections = {"a": ("s1",), "b": ("s1",), "c": ("s2",)}
    assert ndcg_at_k(["a", "b"], sections, {"s1"}) == 1.0
    assert ndcg_at_k(["a", "b", "c"], sections, {"s1", "s2"}) < 1.0
