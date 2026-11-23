# Chapter 56: The economics of tax agents

- `bill_exp.py`: Experiment 1, every cached xAI call priced three ways
  against the provider's own cost. Results: `bill_results.json`.
- `docs.py`, `extract.py`, `stage_exp.py`: Experiment 2, 72 synthetic
  documents read by grok-4.20, grok-4.3 and a parser-first cascade, then
  note, review and letter for 24 households (216 cached calls).
  Results: `stage_results.json`.
- `replay_meter.py`: costs the Chapter 24 reconciliation and Chapter 29
  memo runs from the cache. Results: `meter_results.json`.
- `season_exp.py`: Experiment 3, cost per outcome for the season and
  the silent-error analysis. Planning figures are in `ASSUMPTIONS`.
  Results: `season_results.json`.
- `budget_exp.py`: Experiment 4, a runaway retry loop on 14 April with
  and without the meter. Results: `budget_results.json`.
- `pricing_exp.py`: Experiment 5, fee policies. Results:
  `pricing_results.json`.
- `cache_exp.py`: Experiment 6, prompt order and the provider's cache
  (48 cached calls). Results: `cache_results.json`.
- `lab56.py`: tagging faults and the unattributed line. Results:
  `lab56_results.json`.
- `sources/sources.txt`.

Library: `levy/economics/{prices,bill,router,budget,pricing}.py`.
Tests: `tests/test_economics.py`.
