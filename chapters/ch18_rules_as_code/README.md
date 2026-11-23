# Chapter 18: Rules as code

Code for `levy.rules`: a fact-graph engine (writable/derived facts, completeness,
placeholders, nested defaults and exceptions, Decimal money), rule packs with a
source on every parameter, testing tools, scope checks and a drafting gate.

| Script | What it does | Output |
|---|---|---|
| `golden_ashgrove.py` | Differential test of the 2025 pack on 51 households | `golden_output.json` (0 of 408 fields disagree) |
| `mutants.py` | Ten mutants against seven suites | `mutants_output.json` (10 of 10 killed by some test) |
| `pack_diff.py` | 2025 vs 2026 federal pack diff | `pack_diff_output.json` (36 values, no facts reshaped) |
| `interview_demo.py` | Questions asked for the Carters (17 of 20) | stdout |
| `draft_rules.py` | Model drafts 7 rules in 3 conditions through the gate | `draft_rules_results.json` |

The drafting experiment used a **local** model, qwen3 1.7B through Ollama
(temperature 0, seed 7, thinking off); responses are cached in
`draft_rules_cache.json`, so a rerun reproduces the results offline.
0 of 17 drafts passed their tests.

Tests: `pytest tests/test_rules.py tests/test_rules_authoring.py`.
