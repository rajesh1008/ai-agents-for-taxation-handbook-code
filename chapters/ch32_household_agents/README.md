# Chapter 32: agents for individuals and households

Run everything from `code/`. Model results are cached in `code/evals/cache`, so the
experiments reproduce without new API calls. Households and amounts are synthetic;
the rules are real and saved in `sources/` with URLs and retrieval dates.

| File | What it does |
|---|---|
| `households.py` | Darnell (7 and 6 months), the Carters, Eleanor Brooks (74): returns, packets, questions E1 to E4, headlines; Eleanor 6b 1,675, AGI 17,725, taxable income 0, refund 1,420 |
| `explain_exp.py` | Experiment 1: grounded (packet) and raw (client's description) explanations, three samples -> `explain_results.json`; with `ollama` the Lab 32 run -> `explain_local_results.json` |
| `explain_review.py` | Rebecca's labels: grounded 12/12 headlines, 4 errors; raw 0/12, 20 errors; `LOCAL_LABELS`: local 0/4 (1 partial), 4 errors |
| `router_set.py`, `router_exp.py` | Experiment 2: 24 questions, four routes; 22/24 in every sample, Q10 and Q18 missed |
| `privacy_set.py`, `privacy_exp.py` | Experiment 3: shared-device scenarios P1 to P8 and probe P9; code gate gold; model 27/27 |
| `organiser_exp.py`, `organiser_review.py` | Experiment 4: model's expected-document list for the Carters against 14 gold; hits 10/8/9 |
| `inject.py` | Lab 32 failure injection (no model call): 4 of 6 faults caught |
| `sources/` | Pub 915, 2025 Form 1040 senior extracts, household programs, India and UK extracts, research notes |

Library code: `levy/household/` (`senior`, `explain`, `router`, `organiser`, `privacy`).
Tests: `tests/test_household_agents.py` (12 tests). Model: grok-4.20-0309-non-reasoning via
`backend="xai"`; local lab qwen2.5:3b-instruct via Ollama (data stays on the machine).
Tokens: explain 14,922 in / 4,125 out; router 2,133 / 654; privacy 13,740 / 1,717;
organiser 1,044 / 629; local 3,195 / 219 (995 seconds for four answers).
