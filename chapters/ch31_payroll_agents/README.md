# Chapter 31: payroll and information-reporting agents

Run everything from `code/`. Model results are cached in `code/evals/cache`, so the
experiments reproduce without new API calls. Clients, payees and amounts are synthetic;
the rules are real and saved in `sources/` with URLs and retrieval dates.
**The TIN Matching responder is a simulation**: the real IRS program needs an e-Services login.

| File | What it does |
|---|---|
| `casa_reyes_q2.py` | Casa Reyes Q2 2027 register (58 rows, 7 pay dates), provider draft 941, deposits, ledger; engine L1 8, L2 75,047.31, L12 15,843.74; findings: line 1 9 vs 8, May deposit 2 days late (FTD $93.81), $2,230.77 officer pay in owner draws |
| `exp941.py` | Experiment 1: 941 computed by the model from rows and from totals, and the tie-out review, three samples each -> `exp941_results.json` |
| `tieout_review.py` | Owen's hand labels for the tie-out issues (found / false / note) |
| `w9_set.py` | Twelve W-9s (W01 to W12), synthetic IRS records, gold; engine TIN codes W02 3, W06 2, W07 3 |
| `w9_exp.py` | Experiment 2: model builds payee records, each run through the simulated match -> `w9_results.json` |
| `northbridge_india_tds.py` | Northbridge India Q1 2027-28 Form 140 data: 14 rows, 3 challans, six gold defects D1 to D6 |
| `tds_exp.py` | Experiment 3: model reviews the statement -> `tds_results.json` |
| `tds_review.py` | Rohan's hand labels for the TDS items |
| `inject.py` | Lab 31 failure injection (no model call): 6 of 6 traced faults caught; an unkeyed tip passes every check |
| `sources/` | i941 (2026) and Pub 15 extracts, Pub 2108, Form W-9 (Rev. March 2024), India TDS 2026 extracts, UK PAYE/CIS extracts, TIGTA 2021-40-030 notes |

Library code: `levy/payroll/filings.py`, `levy/payroll/tinmatch.py`, `levy/payroll/india_tds.py`.
Tests: `tests/test_payroll_agents.py` (9 tests). Model: grok-4.20-0309-non-reasoning via
`backend="xai"`. Tokens: E1 22,293 in / 7,623 out; E2 3,591 / 3,658; E3 3,444 / 2,999.
