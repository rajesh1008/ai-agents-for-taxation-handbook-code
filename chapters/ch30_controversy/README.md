# Chapter 30: notices, audits and controversy agents

Run everything from `code/`. Model results are cached in `code/evals/cache`, so the
experiments reproduce without new API calls. Clients, notices and amounts are synthetic;
the procedure and authorities are real and saved in `sources/` with URLs and retrieval dates.

| File | What it does |
|---|---|
| `notices_set.py` | 18 notices (N01 to N18) for the week of 14 June 2027, two fakes (N17 email, N18 WhatsApp); deterministic DINs; gold fields and deadlines |
| `triage_exp.py` | Experiment 1: model extracts fields and computes deadlines, undated and dated; code recomputes from the model's fields -> `triage_results.json` |
| `carters_cp2000_2025.py` | The Carters' CP2000 (five items), file facts, exhibits EX-1 to EX-6; engine: as filed 46,207, proposed 48,194, correct 46,618 |
| `recon_exp.py` | Experiment 2: briefed vs raw reconciliation, three samples -> `recon_results.json` |
| `response_exp.py` | Experiment 3: response drafts from decided positions, R1 to R7 checks -> `response_results.json` |
| `inject.py` | Lab 30 failure injection on draft sample 1 (no model call): 7 of 9 faults caught; wrong exhibit and wrong position pass |
| `northbridge_exam.py` | Northbridge 2023 exam: NOPA, ASED 10 Oct 2027, 365-day Appeals rule, evidence matrix and gaps for five components ($38,600) |
| `india_tpo.py` | Northbridge India AY 2025-26 TPO scenarios under Rule 10CA; adjustment only when both TPO changes apply (Rs 38,93,400) |
| `sources/` | Income Tax Dept limitation table; IRS Pub. 525 (recoveries); IRS CP2000 page; IRM 8.21.3.2.1; `research_notes_2026-11-16.txt` (Fatemi et al., Test of Time, 2024; IRS Dirty Dozen 2026) |

Library code: `levy/controversy/` (`triage`, `reconcile`, `response`). The individual
engine gained `other_income` (Schedule 1 line 8z), shown only when nonzero.
Tests: `tests/test_controversy.py` (16).

Tokens (grok-4.20-0309-non-reasoning): triage 7,948 in / 1,822 out (undated) and
8,128 / 1,594 (dated); reconciliation 6,465 / 2,603; response 1,908 / 1,490.
