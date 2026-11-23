# Chapter 64: Workshop, Lakeview Bakery end to end

Synthetic data throughout. Legal sources in `sources/sources.txt`.

| File | What it does |
|---|---|
| `books2026.py` | Lakeview's 2026 books (Chapter 6 template, Chapter 24 one-offs, Maya's answers), Form 1120-S lines, Schedule K, basis, Maya's 1040 as filed and corrected |
| `year_run.py` | Year-end controls before and after the fixes; `year_results.json` |
| `faults_exp.py` | Thirteen faults across fourteen controls; `faults_results.json` |
| `reviewer_exp.py` | xAI models as second reviewer on seeded packages (cached); `reviewer_results.json` |
| `adjudicate.py` | Records the hand reading of each answer; `adjudication.json` |
| `plan_exp.py` | 2027 salary mix, S election against Schedule C, section 179 against bonus for Indiana; `plan_results.json` |
| `lab64.py` | Regression run; `lab64_results.json` |

Library: `levy/close/yearend.py`. Tests: `tests/test_workshop_small_business.py`.

```bash
cd code
python3 -m chapters.ch64_workshop_small_business.year_run
python3 -m chapters.ch64_workshop_small_business.faults_exp
python3 -m chapters.ch64_workshop_small_business.plan_exp
python3 -m chapters.ch64_workshop_small_business.lab64
```

`reviewer_exp.py` replays from the cache with `backend="xai"`; a cache miss
needs `XAI_API_KEY` in the environment.
