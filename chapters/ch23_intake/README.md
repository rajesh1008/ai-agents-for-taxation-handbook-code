# Chapter 23: The intake and readiness agent

Code for `levy.intake`: the organiser as a fact checklist and filing status as
a fact graph (`organiser.py`); a question checker and templates
(`questions.py`); acceptance of client answers only from the client's own words
(`answers.py`); section 7216 consent checks against Rev. Proc. 2013-14 and a
consent ledger (`consent.py`); readiness states with guards and actors
(`readiness.py`); and channel rules (`channels.py`).

| Script | What it does | Output |
|---|---|---|
| `experiments.py organiser` | 12 cases, 51 fields: fill-all vs unknown+quote vs code acceptance | `organiser_results.json` (14 / 4 / 3 of 29 unstated facts supplied) |
| `experiments.py questions` | 29 unstated facts: email per client vs model per fact vs templates | `questions_results.json` (filing status right 0/9 model, 9/9 templates) |
| `experiments.py answers` | 20 client replies: model alone vs model + `accept` | `answers_results.json` (1 vs 0 hedges accepted) |
| `walkthrough.py` | Margaret Hollis's intake end to end, no model | `walkthrough_output.txt` |

Cases are in `cases.py` (synthetic). Tests: `python -m pytest -q tests/test_intake.py` (9 tests).

Model: xAI `grok-4.20-0309-non-reasoning`, temperature 0 (key from
`XAI_API_KEY` or `~/.secrets/xai.env`; never commit it). Responses are cached
under `evals/cache`, so reruns are free.
