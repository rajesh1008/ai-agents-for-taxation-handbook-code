# Chapter 59: Seasonality, capacity and degradation

No script here calls a model. All inputs are public data (IRS) or the
book's own records (response cache, Chapters 56 to 58).

| Script | What it does | Output |
|---|---|---|
| season_curve.py | 2025 and 2026 weekly tax-pro e-file receipts; Ch58 queue on the 2026 curve | season_results.json |
| season_history.py | Peak week and after-May share, every season 2010-2026 | season_history.json |
| tails_exp.py | Latency percentiles by model from the cache | tails_results.json |
| timeout_exp.py | False breaker trips by timeout, 1,000 simulated days | timeout_results.json |
| capacity_exp.py | Busiest minute against rate limits; box throughput | capacity_results.json |
| lab59.py | Three outages on 14 April through the ladder | lab59_results.json |
| outage_queue.py | Scenario C's confirming minutes in the review queue | outage_queue.json |

Library: `levy/ops/breaker.py`, `levy/ops/ladder.py`. Tests:
`tests/test_ops.py`.

Run from `code/`: `python3 -m chapters.ch59_seasonality.<script>`.
Order matters for two: run `lab59` before `outage_queue`, and
`season_curve` before `outage_queue`.
Planning minutes (keying 6, confirming 3) and the IRS curve as a proxy
for a firm's review load are illustrative.
