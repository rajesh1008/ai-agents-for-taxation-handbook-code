# Chapter 53: Privacy across jurisdictions

Everything here is synthetic: the population of clients by residence,
the Northbridge employee groups, the incident, the erasure requests
and the transfer register. The rules are real as read on the dates in
`sources/sources.txt`; the encoded readings are a map for counsel to
check, and nothing here is legal advice.

| File | What it does | Output |
|---|---|---|
| `population.py` | Synthetic subjects and flows | |
| `applicability_exp.py` | Experiment 1: regimes per flow and per person | `applicability_results.json` |
| `breach_exp.py` | Experiment 2: notification clocks for two incident scenarios | `breach_results.json` |
| `erasure_exp.py` | Experiment 3: twelve erasure requests against retention | `erasure_results.json` |
| `regimes_llm_exp.py` | Experiment 4: two models, eight scenarios (16 cached calls) | `regimes_llm_results.json` |
| `notice_llm_exp.py` | Side check: one model reviews the draft notice (1 cached call) | `notice_llm_results.json` |
| `lab53.py` | Lab 53: the transfer register, as is and with DPF certification | `lab53_results.json` |

Library code: `levy/privacy/regimes.py`, `breach.py`, `erasure.py`,
`transfers.py`. Run from `code/`, e.g.
`python3 -m chapters.ch53_privacy.breach_exp`. Model calls replay from
the cache. Tests: `tests/test_privacy.py`.
