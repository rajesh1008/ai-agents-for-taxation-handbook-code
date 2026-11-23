# Chapter 50: detection, incident response and breach notification

Everything here is synthetic: clients, hosts, events and the attack.
The laws are real as checked on the dates in `sources/sources.txt`;
nothing here is legal advice.

| File | What it does | Output |
|---|---|---|
| `simulate.py` | Baseline fortnight and test week of gateway events, with the incident (off-host and on-host variants) | |
| `detect_exp.py` | Experiment 1: four signals and the page | `detect_results.json` |
| `scope_exp.py` | Experiment 2: logging levels L0-L3 and the notices each triggers | `scope_results.json` |
| `clocks_exp.py` | Experiment 3: two models, two prompts, four scenarios (16 cached calls) | `clocks_results.json` |
| `evidence_exp.py` | Hash-chained evidence log under four kinds of tampering | `evidence_results.json` |
| `lab50.py` | Lab 50: host binding and breadth caps replayed | `lab50_results.json` |

Library code: `levy/incident/signals.py`, `runbook.py`, `clocks.py`,
`evidence.py`. Run from `code/`, e.g.
`python3 -m chapters.ch50_incident_response.scope_exp`. Model calls replay
from the cache with `LEVY_BACKEND=replay`. Tests: `tests/test_incident.py`.
