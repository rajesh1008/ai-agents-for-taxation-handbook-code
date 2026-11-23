# Chapter 2: Levy v0

`lab.py` re-scores cached Levy v0 drafts against Ashgrove-51 and can
inject a stale (pre-act) gold set (`--inject-pre-act-law`). The full
run harness is `evals/harness/run_v0.py`.

```bash
python -m chapters.ch02_levy_v0.lab
pytest chapters/ch02_levy_v0 -q
```
