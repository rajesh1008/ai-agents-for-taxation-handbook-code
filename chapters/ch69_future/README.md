# Chapter 69: Where this is going

| File | What it does |
|---|---|
| `exposure_exp.py` | Experiment 1: Chapter 65's seventeen faults classified by when a tax authority could see them, under 2026 regimes and under ViDA's 2030 digital reporting; verdicts are recorded judgements; `exposure_results.json` |
| `work_exp.py` | Experiment 2: Chapter 5's eighty work units and its decision rule; the share where a person decides; `work_results.json` |
| `lab69.py` | Regression run; `lab69_results.json` |

No model calls. Tests: `tests/test_future.py`.

```bash
cd code
python3 -m chapters.ch69_future.exposure_exp
python3 -m chapters.ch69_future.work_exp
python3 -m chapters.ch69_future.lab69
```
