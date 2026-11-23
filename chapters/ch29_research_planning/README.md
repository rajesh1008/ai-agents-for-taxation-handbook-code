# Chapter 29: research and planning agents

Run everything from `code/`. Model results are cached in `code/evals/cache`, so the
experiments reproduce without new API calls. The Reyes figures are synthetic; the
authorities are real and saved in `sources/` with their URLs and retrieval dates.

| File | What it does |
|---|---|
| `facts.py` | Casa Reyes Taqueria LLC and the Reyes household, April 2027; file record; forecasts; draft balance sheet |
| `questions.py` | 14 research questions with typed gold answers and supporting paragraph ids |
| `research_exp.py` | Closed book vs BM25-retrieved vs oracle paragraphs -> `research_results.json` |
| `closed_cite_review.py` | Hand review of all 32 closed-book citations (A/B/C/U) |
| `memo_exp.py` | Memo drafts, prose with bracket ids (v1) and structured JSON with quotes (v2) -> `memo_results.json` |
| `plan_exp.py` | The model computes the 2027 scenarios itself; compared with the engine -> `plan_results.json` |
| `inject.py` | Lab 29 failure injection: seeds faults into cached draft v2 s2 and reruns the memo checks (no model call) |
| `sources/` | IRC s.1362, Treas. Reg. s.301.7701-3, Rev. Proc. 2013-30, Form 2553 instructions, Pub. 3402, Circular 230 s.10.37, Rev. Proc. 2026-35, SSA 2027 base, IRS reasonable-compensation page, The Tax Adviser (Apr. 2020); `research_notes_2026-11-16.txt` (Dahl et al. 2024; Mata v. Avianca) |

Library code: `levy/research/` (`authorities`, `verify`) and `levy/planning/scenario.py`.
The 2027 federal parameters were added to `levy/rules/packs/us_federal.py`,
`levy/entities/qbi.py` and `levy/entities/selfemp.py`. Tests: `tests/test_research_planning.py`.
