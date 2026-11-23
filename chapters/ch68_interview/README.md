# Chapter 68: The tax-AI interview, from both sides

| File | What it does |
|---|---|
| `takehome.py` | The take-home brief, eight examples, sixteen hidden cases, a reference solution and the grader |
| `takehome_exp.py` | Experiment 1: two xAI models x three samples answer the take-home; code checked, run in a subprocess with a decoy HOME, graded and scanned with Chapter 66's tells; `takehome_results.json` (USD 0.105) |
| `qa_bank.py` | Parses every chapter's interview section into question, strong answer and weak answer (679 at Chapter 68) |
| `judge_exp.py` | Experiment 2: a model judge picks the stronger answer for 40 bank questions in three conditions and both orders; `judge_results.json` (USD 0.7224) |
| `lab68.py` | Regression run; `lab68_results.json` |

Tests: `tests/test_interview.py`.

```bash
cd code
python3 -m chapters.ch68_interview.takehome
python3 -m chapters.ch68_interview.qa_bank
python3 -m chapters.ch68_interview.lab68
```
