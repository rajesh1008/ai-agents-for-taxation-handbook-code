# Chapter 39: Gold sets with CPAs

All cases are synthetic. Scripts run from `code/`.

| Script | What it does | Output |
|---|---|---|
| `synth.py` | boundary (185), interior (45) and rounding-sensitive (87) cases; regions, coverage, thresholds, edges | - |
| `python3 -m chapters.ch39_gold_sets.diff_exp` | engine vs fact graph on Ashgrove-51 and all constructed cases | `diff_results.json` |
| `python3 -m chapters.ch39_gold_sets.diff_exp --oracle` | engine vs PolicyEngine-US (pinned) with reasons | `oracle_results.json` |
| `pe_oracle.py`, `pe_whatif.py` | run in a separate venv with `policyengine-us` (2.152.15) | `pe_oracle_ty2025.json`, `eitc_w_results.json` |
| `python3 -m chapters.ch39_gold_sets.lab39` | 15 engine mutants plus 6 held-out, against three sets | `lab39_results.json` |
| `rubrics.py` | desk and memo rubrics; `check()` | - |
| `python3 -m chapters.ch39_gold_sets.rubric_exp` | model annotators under four rubrics, two runs each (cached; `LEVY_BACKEND=replay`) | `rubric_results.json` |
| `TCB=/path python3 -m chapters.ch39_gold_sets.scope_exp` | TaxCalcBench TY2025 scope screen (file names and section values only) | `scope_results.json` |
| `python3 -m chapters.ch39_gold_sets.drift_exp` | 2025/2026/2027 packs on the same inputs | `drift_results.json` |

Key results: engine vs fact graph 0 disagreements on 368 cases; PolicyEngine
differences all explained (rounding, Tax Table); EITC computed by the oracle on
10 of 51 Ashgrove returns; mutants killed 7 (Ashgrove-51), 11 (boundary),
9 (interior+rounding), 15 (all) of 15; held-out 6 of 6; rubric kappa vs hand
labels: vague 0.03/-0.03, code book 0.32/0.34, anchored 0.14/0.13, itemised
0.66/0.71; TaxCalcBench TY2025 in scope at most 9 of 50.

TaxCalcBench notice (kept as its licence asks): TAXCALCBENCH: EVALUATION ONLY.
DO NOT USE FOR MODEL TRAINING. Nothing from the benchmark is stored here
except case ids and counts.
