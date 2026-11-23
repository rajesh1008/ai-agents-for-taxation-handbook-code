# Chapter 60: Observability, lineage and record retention

No script here calls a model. Run from `code/` in this order:

| Script | What it does | Output |
|---|---|---|
| trace_exp.py | Spans for the peak day, normal and Lab 59 Scenario B; size with and without content; slowest returns explained | trace_results.json |
| lineage_exp.py | Carters' TY2026 lineage, declared vs discovered by perturbation; corrected 1099-B; line 7 upstream | lineage_results.json |
| merkle_exp.py | A season's ledger (40,668 entries) as a hash chain and an RFC 9162 Merkle tree; proofs; tampering | merkle_results.json |
| retention_exp.py | Twelve seasons of the retention policy with exam holds (IRS Data Book rate) and erasure requests | retention_results.json |
| lab60.py | Five questions answered from the stores, timed and checked | lab60_results.json |

Library: `levy/obs/trace.py`, `lineage.py`, `merkle.py`, `retention.py`.
Tests: `tests/test_obs.py`.

Illustrative inputs: hold timing (placed 18 months after filing, two
years long), ten erasure requests a year, four review events per
return, and the Carters' lineage size as the per-return lineage size.
Sources: `sources/sources.txt`; the IRS Data Book table is saved there.
