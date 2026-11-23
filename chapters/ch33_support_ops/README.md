# Chapter 33: agents for tax-software support operations

Run everything from `code/`. Model results are cached in `code/evals/cache`, so the
experiments reproduce without new API calls. Kestrel Software, its contacts, tickets
and staffing numbers are synthetic; the rules and public service figures are real and
saved in `sources/` with URLs and retrieval dates.

| File | What it does |
|---|---|
| `operation.py` | Peak-day shape (28 half-hours, 6,000 calls), AHT 840 s, 80% in 60 s, occupancy cap 0.9, shrinkage 26%, `day_plan` |
| `staffing_exp.py` | Experiment 1: Erlang C against simulation (5 seeds x 1,000 intervals), pooling, AHT curves 720/840/960 -> `staffing_results.json`; peak 287 calls needs 143 (149 with the cap), 202 scheduled |
| `roster_exp.py` | Experiment 2: three shift menus (2,872 / 2,768 / 2,356 paid hours) and the season hiring plan with and without the learning curve -> `roster_results.json` |
| `contacts.py`, `classify_exp.py` | Experiment 3: 36 contacts, eight categories; 34/33/33 of 36, C15 and C26 under-escalated every sample |
| `tickets.py`, `assist_exp.py`, `assist_review.py` | Experiment 4: grounded vs raw drafts for T1 to T9; grounded 23 right, 4 partial, 0 wrong; raw 12 wrong. `assist_results_prefix.json` keeps the run before the KB code-regex fix |
| `simulation.py`, `sim_exp.py`, `sim_review.py` | Experiment 5: simulated callers V1 to V4, rubric R1 to R4, grader with and without the article (82/96 vs 90/96) |
| `inject.py` | Lab 33 failure injection (no model call): 4 of 5 faults caught, invented history missed |
| `sources/` | MeF reject rules and AGI FAQ, TAS phone review, HMRC Q2 2026, preparer definition, IRS scam signs, India ITD help desk, research notes |

Library code: `levy/support/` (`erlang`, `sim`, `roster`, `season`, `taxonomy`, `kb`, `checks`).
Tests: `tests/test_support_ops.py` (12 tests). Model: grok-4.20-0309-non-reasoning via
`backend="xai"`. Tokens: classify 3,057 in / 971 out; assist 31,230 / 8,227;
simulated caller 27,046 / 1,729; grader 34,158 / 8,803.
