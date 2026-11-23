# Chapter 26: the review agent

Run from `code/`:

| Command | What it shows |
|---|---|
| `python -m chapters.ch26_reviewer.carters_review` | 1 WARN (`BAL_DUE_HIGH`), 7 variances, 0 tie-out flags, 2 opportunities, 10 memo points (2 accepted), 0 `check_memo` issues |
| `python -m chapters.ch26_reviewer.memo_exp` | free model memo 1 point, grounded 4, structured 10; 0 issues each (xAI, cached) |
| `python -m chapters.ch26_reviewer.bench` | seeded-defect bench: 11 seeds + clean copy, four reviewers (xAI, cached, sample=1, max_tokens 2500) |

Bench summary (`bench_results.json`):

| | Deterministic | Model | Grounded | Committed |
|---|---|---|---|---|
| Seeds caught /11 | 9 | 10 | 11 | 7 |
| Beyond clean baseline | 9 | 5 | 7 | 5 |
| Lines per return | 2.0 | 12.1 | 13.1 | 9.6 |
| Precision | n/a | 0.083 | 0.089 | 0.078 |

Modules: `levy.review` (diagnostics, variance, tieout, opportunities, memo, provenance).
Tests: `pytest tests/test_review.py -q` (13).
