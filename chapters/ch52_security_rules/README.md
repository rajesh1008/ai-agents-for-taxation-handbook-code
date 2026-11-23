# Chapter 52: Security rules: GLBA, the WISP and the IRS publications

Everything here is synthetic: the 2025 and 2028 plans, the client
inventory, the roster and grants. The system side of the drift check
is the book's own Chapter 44 threat model snapshot. The rules are
real as saved and checked on the dates in `sources/sources.txt`;
nothing here is legal advice.

| File | What it does | Output |
|---|---|---|
| `controls.py` | 21 firm controls mapped to the Safeguards Rule, SOC 2, ISO 27001 and ISO 42001; gaps under the claimed and actual consumer counts | `controls_results.json` |
| `wisp_drift_exp.py` | Experiment 1: the 2025 plan and the 2028 rewrite against the built system | `wisp_drift_results.json` |
| `retention_exp.py` | Experiment 2: records past the two-year disposal window, today and projected; consumers held | `retention_results.json` |
| `access_exp.py` | Experiment 3: access review on the whole population, and how often a 25-grant sample catches each exception | `access_results.json` |
| `wisp_llm_exp.py` | Experiment 4: two models, two prompts, status per 314.4 element (4 cached calls) | `wisp_llm_results.json` |
| `lab52.py` | Lab 52: the 314.4(i) report to the partners and a hashed evidence manifest | `pack/` |

Run order: `retention_exp` before `controls` (it reads the consumer
count) and all four before `lab52`. Library code:
`levy/compliance/safeguards.py`, `crosswalk.py`, `wisp.py`,
`retention.py`, `access.py`, `report.py`. Run from `code/`, e.g.
`python3 -m chapters.ch52_security_rules.access_exp`. Model calls
replay from the cache. Tests: `tests/test_compliance.py`.
