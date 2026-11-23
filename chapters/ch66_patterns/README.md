# Chapter 66: Patterns and anti-patterns

| File | What it does |
|---|---|
| `catalogue.py` | Forty patterns (id, group, chapters, failure, test) and thirty anti-patterns (tell, replacement); `check()` verifies every named test exists |
| `audit.py` | Experiment 1: six anti-pattern tells scanned with `ast`, each hit read and recorded; `audit_results.json` |
| `mutate_exp.py` | Experiment 2: fifteen mutations, full suite per mutation on a scratch copy; `mutate_results.json` (first run kept as `mutate_results_before.json`) |
| `lab66.py` | Regression run; `lab66_results.json` |

No model calls. Tests: `tests/test_patterns.py`.

```bash
cd code
python3 -m chapters.ch66_patterns.catalogue
python3 -m chapters.ch66_patterns.audit
python3 -m chapters.ch66_patterns.mutate_exp   # about four minutes
python3 -m chapters.ch66_patterns.lab66
```
