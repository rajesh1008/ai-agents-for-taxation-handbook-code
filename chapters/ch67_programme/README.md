# Chapter 67: Starting a tax-AI programme

| File | What it does |
|---|---|
| `discovery.py` | Ten synthetic interview notes from Halvorsen's discovery week and fourteen planted items (K01-K14) |
| `discovery_exp.py` | Experiment 1: two xAI models x three samples synthesise the notes into constraints, conflicts, act-now items and a first pilot; keyword scoring; `discovery_results.json` (USD 0.0586) |
| `adjudicate.py` | Hand adjudication of the six answers on six judgement tests (J1-J6) |
| `pilots.py` | Twelve pilot candidates scored with Chapter 5's `Opportunity`, plus units in ninety days and blockers; the first-pilot rules |
| `pilot_exp.py` | Experiment 2: ranking with and without the rules, and 10,000 perturbed draws; `pilot_results.json` |
| `case_exp.py` | Experiment 3: business case by month over 36 months, four scenarios and a tornado; `case_results.json` |
| `lab67.py` | Regression run; `lab67_results.json` |

All scores, hours, rates and fees are illustrative. Tests:
`tests/test_programme.py`.

```bash
cd code
# Experiment 1 needs the xAI key; cached answers replay offline
python3 -m chapters.ch67_programme.adjudicate
python3 -m chapters.ch67_programme.pilot_exp
python3 -m chapters.ch67_programme.case_exp
python3 -m chapters.ch67_programme.lab67
```
