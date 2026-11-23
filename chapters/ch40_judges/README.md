# Chapter 40: judges for tax work, and their limits

An explanation judge for the answer desk (Chapter 38), validated
against labels, tested for bias, corrected for its error rates and
re-run on a second model. Judge calls went to
grok-4.20-0309-non-reasoning and grok-4.3 at temperature 0; every
response is cached, and `LEVY_BACKEND=replay` forbids network calls.

| File | What it does |
| --- | --- |
| `data.py` | 222 labelled items (81 originals, 139 constructed, 2 real), 29 subtle errors, padding and authority variants |
| `judge.py` | BASE, REFERENCE, DEFINITIONS and PAIR prompts; `verdict`, `judge`, `pair`, `config` |
| `codecheck.py` | `rate_claim` (implied arithmetic) and `grounded_why` (does a FAIL quote the answer?) |
| `adjudication.py` | hand reading of every original a judge failed |
| `judge_exp.py` | all experiments; writes `judge_results.json` |
| `sources/` | verified references |

Shared code: `levy/evals/judge_stats.py` (sensitivity, specificity,
Rogan-Gladen, bootstrap).

    python3 -m chapters.ch40_judges.judge_exp
    python3 -m pytest -q tests/test_judges.py

Headline results: correct answers failed (of 81) base 5, reference 17,
grok-4.3 0; subtle errors caught (of 29) 23, 26, 29; rate check 21 of
21; corrected rate on a 10% mix 5.7% (0-29.3%) and 10.0% (0-23.3%);
adding a definition of "saved" cut false alarms 17 to 6 and subtle
catches 26 to 16. 1,460 calls, 1,519,139 input and 30,497 output
tokens.
