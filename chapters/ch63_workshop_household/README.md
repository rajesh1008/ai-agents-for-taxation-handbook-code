# Chapter 63: Workshop, the Carter household end to end

Run from `code/`:

| Script | What it does | Output |
|---|---|---|
| `python3 -m chapters.ch63_workshop_household.packet` | Prints the 20-document TY2026 packet | stdout |
| `python3 -m chapters.ch63_workshop_household.year_run` | Experiment 1: the year with every control on | `year_results.json` |
| `python3 -m chapters.ch63_workshop_household.faults_exp` | Experiment 2: 15 faults against 12 controls | `faults_results.json` |
| `python3 -m chapters.ch63_workshop_household.chatbot_exp` | Experiment 3: models alone on the packet (xAI, cached) | `chatbot_results.json` |
| `python3 -m chapters.ch63_workshop_household.plan_exp` | Experiment 4: TY2027 plan | `plan_results.json` |
| `python3 -m chapters.ch63_workshop_household.lab63` | Lab 63: the Carters run | `lab63_results.json` |

New library code: `levy/planning/estimates.py` (Form 2210 regular
method), `levy/planning/project2027.py` (Rev. Proc. 2026-35),
`levy/review/rsu_tie.py`, and a `BAS` rule in
`levy/controversy/reconcile.py`. Tests: `tests/test_workshop_household.py`.

All households are synthetic.
