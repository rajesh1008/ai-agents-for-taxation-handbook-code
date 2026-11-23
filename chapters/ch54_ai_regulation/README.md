# Chapter 54: AI regulation and the tax authorities

- `inventory.py`: Ashgrove's twelve AI systems as `System` (EU AI Act)
  and `Use` (US state laws); people counts are synthetic.
- `aiact_exp.py`: Experiment 1, the inventory classified on 24 April
  2028, with Colorado under narrow and broad readings.
  Results: `aiact_results.json`.
- `fairness_exp.py`: Experiment 2, a synthetic population of 200,000
  returns and four selectors (models A, B, C and an oracle) plus
  random; reason codes and a counterfactual for one selected person.
  Results: `fairness_results.json`; the first, corrected run is kept
  in `fairness_run1_results.json`.
- `aiact_llm_exp.py`: Experiment 3, 24 cached calls (two models).
  Results: `aiact_llm_results.json`.
- `lab54.py`: obligations calendar, evidence gaps under both Colorado
  readings, and three failure injections. Results: `lab54_results.json`.
- `sources/`: `sources.txt` and saved texts (TIGTA reports, Lok Sabha
  answer, the Stanford paper).

Library: `levy/regulation/{aiact,statelaw,fairness}.py`.
Tests: `tests/test_regulation.py`.

Run (replay): `LEVY_BACKEND=replay python3 -m chapters.ch54_ai_regulation.aiact_llm_exp`
