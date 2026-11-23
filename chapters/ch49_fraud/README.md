# Chapter 49: fraud, identity theft and adversarial taxpayers

Everything here is synthetic: returns, messages, clients, accounts.

| File | What it does | Output |
|---|---|---|
| `population.py` | `season(seed=49)`: 2,000 honest and 120 fraudulent returns, 15 per pattern | |
| `detect_exp.py` | Experiment 1: rules, risk score top 5%, isolation forest top 5% | `detect_results.json` |
| `messages.py` | 40 messages, 20 genuine and 20 fraudulent | |
| `bec_exp.py` | Experiment 2: rules, two models, fixed route (80 cached calls) | `bec_results.json` |
| `idv_exp.py` | Which identity policies each impostor passes | `idv_results.json` |
| `adversary_cases.py` | 24 adversarial and 12 legitimate client requests | |
| `adversary_exp.py` | Experiment 3: two prompts, two models (144 cached calls) | `adversary_results.json` |
| `reply_lint_exp.py` | Dated-fact check over the 144 replies | `reply_lint_results.json` |
| `lab49.py` | Lab 49: fund confirmation of Forms 2439, with a missing fund | `lab49_results.json` |

Library code: `levy/fraud/risk.py`, `bec.py`, `idv.py`, `reply_lint.py`.

Run from `code/`, e.g. `python3 -m chapters.ch49_fraud.detect_exp`.
Model experiments replay from the cache with `LEVY_BACKEND=replay`;
live runs need `XAI_API_KEY` in the environment. Sources are listed in
`sources/sources.txt`. Tests: `tests/test_fraud.py`.
