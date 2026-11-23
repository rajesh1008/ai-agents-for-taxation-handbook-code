# Chapter 61: Build, buy or configure

None of these scripts makes a model call. eval_exp and lab61 replay
cached answers from Chapters 56-58 with live calls disabled.

- `market.py` - Experiment 1: fifteen dated announcements -> market.csv,
  market_results.json. URLs in sources/sources.txt.
- `eval_exp.py` - Experiment 2: five stand-in products (P1-P5 are
  model configurations from Ch56/57, not vendor products) on 72 and
  120 documents; scorecard, demo odds, claims, paired tests, trial
  size, pilot seeding -> eval_results.json.
- `tco_exp.py` - Experiment 3 (illustrative): three-year cost of build,
  buy, configure and hybrid -> tco_results.json.
- `lab61.py` - Lab 61: scorecard plus diligence decision for two
  stand-in vendors (answers illustrative) -> lab61_results.json.

Library: levy/procure (scorecard, diligence, tco). Tests:
tests/test_procure.py.

Run from code/: `LEVY_BACKEND=replay python3 -m chapters.ch61_build_buy.eval_exp`
