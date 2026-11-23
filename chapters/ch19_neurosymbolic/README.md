# Chapter 19: Neuro-symbolic tax reasoning

Code for `levy.neurosym`: narrative cases with answers from the 2025 rule pack,
a fact parser with a form-based validator, a direct-answer baseline, the
penalty-based cost model (after Jurayj, Holzenberger and Van Durme), agreement
policies, retrieved exemplars, an independent pattern reader and an
explanation check.

| Script | What it does | Output |
|---|---|---|
| `experiment.py [n]` | Direct vs parsed on 24 cases, agreement policies, priced | `experiment_results.json`, `experiment_output.txt` |
| `exemplar_run.py` | Parsed with two retrieved worked cases | `exemplar_results.json` |
| `analyse.py` | Adds the pattern-reader policy, error kinds and sizes (no model calls) | `analysis_results.json` |

Model: xAI `grok-4.20-0309-non-reasoning`, temperature 0, through the
OpenAI-compatible API (`LEVY_BACKEND=xai`, key from `XAI_API_KEY` or
`~/.secrets/xai.env`). Set `LEVY_BACKEND=llamacpp` or `ollama` for a local model.
Responses are cached under `evals/cache`, so a rerun reproduces the tables offline.

Results (24 cases): direct 4 correct, break-even $252.29; parsed 23 correct
(one wages sum wrong by $100), $0.00; two exemplars 24 correct; parsed + pattern
reader 23 correct, 1 refused, $11.25.

Tests: `pytest tests/test_neurosym.py`.
