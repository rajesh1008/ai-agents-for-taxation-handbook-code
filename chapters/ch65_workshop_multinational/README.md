# Chapter 65: Workshop, Northbridge Components end to end

Synthetic data throughout. Legal sources in `sources/sources.txt`.

| File | What it does |
|---|---|
| `group2026.py` | The 2026 decision ledger (15 decisions), Q4 intercompany records, gateway log extract, data transfers, and the seventeen faults |
| `year_run.py` | Ten group controls over the ledger; `year_results.json` |
| `faults_exp.py` | Seventeen faults, one per run; `faults_results.json` |
| `obligations_exp.py` | xAI models list the group's obligations, scored against 34 (cached); `obligations_results.json` |
| `plan_exp.py` | Three transfer-pricing policies, base and shifted range; `plan_results.json` |
| `lab65.py` | Regression run; `lab65_results.json` |

Library: `levy/close/intercompany.py`; `GROUP_IDENTIFIERS` in
`levy/gateway/policy.py`. Tests: `tests/test_workshop_multinational.py`.

```bash
cd code
python3 -m chapters.ch65_workshop_multinational.year_run
python3 -m chapters.ch65_workshop_multinational.faults_exp
python3 -m chapters.ch65_workshop_multinational.plan_exp
python3 -m chapters.ch65_workshop_multinational.lab65
```

`obligations_exp.py` replays from the cache with `backend="xai"`; a cache
miss needs `XAI_API_KEY` in the environment.
