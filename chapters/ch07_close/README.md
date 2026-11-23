# Chapter 7: Close, reconciliation and cleanup

| File | What it does |
|---|---|
| `make_casa_reyes.py` | Synthetic Casa Reyes Taqueria bank and book data, Oct 2025 - Jun 2026, with injected errors recorded in `injected.json` |
| `casa_reyes.py` | The lab: read-only diagnosis, detection score, monthly reconciliation before and after, fixes with a log, payee rules |
| `close_gates.py` | Lakeview's June 2026 close as ten evidence gates |
| `flag_personal.py` | A model flags payees that might be personal, as questions for the owner (`--backend replay` offline) |

Library code: `levy/close/recon.py` (matcher, clean-vs-balanced report),
`levy/close/gates.py` (close engine), `levy/close/cleanup.py` (diagnosis, payee rules).

```bash
python -m chapters.ch07_close.casa_reyes
python -m chapters.ch07_close.close_gates
pytest tests/test_close.py -q
```

All data is synthetic. Not tax advice.
