# Evaluation harness

An offline harness that measures how well Salesforce Buddy retrieves and answers, for the
dissertation's comparative study. It does not change the chatbot: it runs the same Claude
generator over a fixed benchmark, once per system, and scores the results.

## What it compares

| ID | System |
| --- | --- |
| S0 | Claude with no retrieval (what a general chatbot gives a newcomer) |
| S1 | BM25 keyword search, fixed 512-token chunks, top 5 fed to Claude |
| S2 | Dense vector RAG (bge-small-en-v1.5), fixed 512-token chunks |
| S3 | Hybrid: BM25 + dense fused with Reciprocal Rank Fusion (k = 60) |
| S4 | S3 + cross-encoder reranker (bge-reranker-base) + structure-aware chunks + Jira expansion + abstention |

Ablations of S4 (`--ablations`): `S4-no-rerank`, `S4-fixed-chunks`, `S4-no-jira`, `S4-no-abstain`.

Every system uses the same corpus, the same generator model and the same answer prompt
(`RAG_SYSTEM_PROMPT` in `app/prompts.py`; S0 uses the chatbot's normal prompt), so differences
come from retrieval alone.

## What it measures

**Retrieval** (answerable questions only, K = 1, 3, 5, 10): Precision@K, Recall@K, Hit@K, MRR, nDCG@10.
Gold labels are *sections* (a heading of a document, a Jira story or its acceptance criteria, a test
case), not chunk ids, so the same labels work for every chunking strategy. A retrieved chunk is
relevant when it overlaps a gold section; Recall@K counts the share of gold sections covered.

**Answers**, scored by an LLM judge (default `claude-opus-5-5`, a different and larger model than
the generator, to reduce self-preference bias). One judge call per answer splits it into claims and
labels each one against the retrieved context and the gold answer:

| Metric | Definition |
| --- | --- |
| correct | share of answers scored 4 or 5 out of 5 against the gold answer; for unanswerable questions, share that abstained |
| correctness | mean 1 to 5 score |
| faithfulness | share of claims supported by the retrieved context (RAG systems only) |
| hallucination | share of answers with at least one unsupported or contradicted claim |
| citation_accuracy | share of cited passages that support the sentence citing them |
| abstain_correct | on unanswerable questions, share correctly declined |
| wrong_abstain | on answerable questions, share wrongly declined |

Also logged: retrieval and generation latency (p50, p95) and input/output tokens per query
(multiply by the current per-token price to get cost per query).

**Statistics:** 95% bootstrap confidence intervals for every mean; S4 against each other system
with the Wilcoxon signed-rank test (scores) and the exact McNemar test (correct/incorrect,
hallucinated/not), paired on the same questions.

## Setup

```
cd backend
pip install -r requirements.txt -r requirements-eval.txt
```

The first dense or reranker run downloads the models from Hugging Face (about 0.5 GB) and runs on CPU.
Answer runs need `ANTHROPIC_API_KEY` in `backend/.env`, like the app.

## Running it

```
python -m eval.benchmark                      # check the benchmark and see counts
python -m eval.run --retrieval-only           # S0-S4 retrieval metrics on the test split, no API cost
python -m eval.run --split dev --limit 10     # small paid trial run, check answers look right
python -m eval.run                            # full run on the test split
python -m eval.run --ablations                # add the S4 ablations
python -m eval.run --embedder minilm --reranker minilm   # compare model choices
```

Other options: `--systems S0,S2,S4`, `--split dev|test|all`, `--threshold 0.3`,
`--generator-model claude-haiku-5-5`, `--judge-model ...`, `--effort low|medium|high`, `--out folder`.
Run `python -m eval.run --help` for the full list.

Each run writes a folder under `eval/results/` (git-ignored) with:

- `summary.md`: the tables for the report (retrieval, answers, latency, by question type, significance)
- `summary.csv`, `per_item.csv` (every answer, judge reason and claim labels, for error analysis), `significance.csv`
- `recall_at_k.png`, `answer_metrics.png` (if matplotlib is installed)
- `config.json`: models, threshold and settings, for reproducibility

LLM calls are cached in `eval/.cache/` (git-ignored), so re-running only re-scores and costs nothing.
Delete the folder to force fresh calls.

**Abstention threshold (C3):** unless `--threshold` is given, it is tuned on the dev split (the
reranker-score cut-off that best separates answerable from unanswerable questions, by balanced
accuracy) and then applied to the test split. The tuned value is in `config.json`.

**Offline smoke test:** `--embedder hashing --reranker overlap` swaps in lexical stand-ins that need no
download. The results file is marked "do not report"; use it only to check the harness runs.

## The starter corpus

`corpus/` holds a small, fully fictional corpus written for this study, so the work does not
depend on company approval:

- `public/`: 12 notes on Salesforce concepts testers need (sandboxes, security model, automation,
  Apex tests, deployment, data tools, debugging, Service Cloud, Experience Cloud, Lightning pages,
  types of testing), written in our own words. Check each fact against
  the current Salesforce documentation before relying on it, and record the date you checked.
- `project/`: 17 documents for an imaginary Service Cloud claims project, "Helios" (environments,
  test strategy, release process and history, defect process, onboarding, test data, automation,
  glossary, UAT, Home claims, customer portal, integrations, performance, accessibility, Jira usage,
  data migration). Several cover look-alike topics on purpose (Motor vs Home routing, UAT vs
  regression, the portal flow vs FNOL) so that retrieval has near-miss distractors to get wrong.
- `jira/issues.json`: 20 Jira-style stories with acceptance criteria and links, and 45 Xray-style test cases.

To add documents, drop Markdown files into `public/` or `project/` (`# Title`, then `## Section`
headings) or add stories to the JSON. Section ids are `filename#heading-slug`.

## The starter benchmark

`benchmark/questions.jsonl` has 105 questions: 32 concept, 36 project process, 16 Jira story,
10 multi-hop and 11 unanswerable, split 33 dev / 72 test. **All items are drafts written by Claude**
(`"status": "draft"`): each needs human review (keep, edit or drop; check the gold answer and gold
sections) before results are reported. The plan's target is about 180 items, with seed questions
from QA colleagues and a 40-item overlap labelled by a second annotator for Cohen's kappa.

Each line: `id`, `question`, `type`, `gold_answer`, `gold_sections`, `split`, `difficulty`,
`status`, `annotator`. `python -m eval.benchmark` rejects unknown gold sections, duplicate ids and
unanswerable items with gold sections.

## Known limits of this first version

- The corpus is still small (236 sections), so retrieval scores are high for every system and the
  differences are narrow. Adding a public Salesforce documentation snapshot will make retrieval
  harder and separate the systems more clearly.
- Judge validation against human labels (Cohen's kappa on about 50 answers) is not automated yet:
  use `per_item.csv` to sample answers for hand labelling.
- Metamorphic tests (paraphrase invariance, irrelevant-document and injected-instruction robustness)
  and RAGAS cross-checks are next steps.
- Access-group filtering for the security design is not part of the retrieval yet.
