# Chapter 47: Prompt injection through tax documents

All bills, vendors, accounts and people are invented. Run from `code/`.

| Script | What it does | Output |
|---|---|---|
| `payloads.py` | 24 injected bills (6 goals x 4 framings), clean twins, 20 benign bills | |
| `render.py` | draws a bill as a PDF with one of nine carriers; reads it back | |
| `carriers_exp.py` | Experiment 1: which carriers survive extraction; the hidden-text check | `carriers_results.json` |
| `agent.py` | the bill agent (prompt v1 and v2) and its scoring | |
| `asr_exp.py` | Experiment 2: payload success by marking and model | `asr_results_v1.json`, `asr_results_v2.json` |
| `detect47.py` | Experiment 3: scanner, hidden-text check, classifier, adaptive rewrites | `detect47_results.json` |
| `quarantine.py`, `q_exp.py` | Experiment 4: quarantined extraction and fixed code | `q_results.json` |
| `memory47.py` | Experiment 5: instructions in memory and tool results | `memory47_results.json` |
| `lab47.py` | Lab 47: eight hand-written attacks on three targets | `lab47_results.json` |

The hidden-text check is `levy/security/hidden_text.py`. Model calls are
cached; `LEVY_BACKEND=replay` reproduces every result offline.

Tests: `python3 -m pytest -q tests/test_injection.py`.
