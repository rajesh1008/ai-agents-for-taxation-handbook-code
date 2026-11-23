# Chapter 45: PII and taxpayer data

All data here is synthetic. Every identifier passes its validity rule
and belongs to nobody. Run from `code/`.

| Script | What it does | Output |
|---|---|---|
| `corpus.py` | builds the four 160-text sets | `corpus.json`, `messy.json`, `heldout.json`, `heldout2.json` |
| `detect_exp.py` | Experiment 1: detectors by set | `detect_results.json`, `preds/` |
| `vault_exp.py` | Experiment 2: redact, call, restore | `vault_results.json` |
| `ci.py` | norms, the Pune packet experiment, the gate | `pune_results.json` |
| `names_exp.py` | Section 45.5: third-party names, numbers in words | `names_results.json` |
| `desk_min.py` | Experiment 3: what the desk sends | `desk_min_results.json` |
| `lab45.py` | Lab 45: canaries | `lab45_results.json` |

Everything that calls a model is cached; `LEVY_BACKEND=replay`
reproduces the results without network access. The `qwen3b` arms need
Ollama with `qwen2.5:3b-instruct`.

Tests: `python3 -m pytest -q tests/test_pii.py`.
