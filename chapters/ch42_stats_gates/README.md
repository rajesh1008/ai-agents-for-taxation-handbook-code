# Chapter 42: statistics, variance and release gates

Intervals for small evaluation sets, the noise floor from repeated
runs, paired comparisons of prompts and models on the desk as deployed,
a precise invented-figure check, evals in CI, and release gates by risk
tier. Desk runs use Chapter 38's desk, questions and checks unchanged,
on grok-4.20-0309-non-reasoning and grok-4.3. Every response is cached;
`LEVY_BACKEND=replay` forbids network calls.

| File | What it does |
| --- | --- |
| `runs.py` | v1 x6, v2 x6 (t 0.7), v2 x3 (t 0), v2 on grok-4.3 x3; scored with and without the guard |
| `checks42.py` | `invented`: no dollar figure that no tool or client supplied, allowing honest rounding |
| `intervals.py` | Wald, Wilson, Clopper-Pearson on Part VI's headlines; coverage simulation |
| `variance.py` | noise floor, flaky questions, temperature 0, paired comparisons, intervals |
| `gates_exp.py` | the gates on this week's candidates; per-item files in `results/` |
| `plan.py` | Lab 42: households needed for a T3 pass |
| `canary.py` | the nightly live canary with a binomial floor |
| `sources/` | verified references |

Shared code: `levy/evals/stats.py`, `levy/evals/gate.py`.
CI: `docs/ci/evals.yml` (copy to `.github/workflows/` to enable).

    python3 -m chapters.ch42_stats_gates.runs
    python3 -m chapters.ch42_stats_gates.variance
    python3 -m chapters.ch42_stats_gates.gates_exp
    python3 -m pytest -q tests/test_stats_gates.py

Scoring uses Chapter 38's checks with the zero rule repaired to accept
"stay"/"remain" (checks42.gold_figure_present; Chapter 38 Exercise 3).
Headline results: code-check passes per run v1 39-41, v2 38-42; with
the guard v1 44.0, v2 46.7 (paired +5.3, 0.0 to +11.7), grok-4.3 48.7
(+4.0 over grok-4.20, +0.3 to +8.3). Temperature 0: 18/50 answers
identical over three runs. Precise check: invented figures v1 9/300,
v2 0/300, grok-4.3 0/150. Gates: desk v2 PASS, grok-4.3 HOLD at two
runs then PASS, intake v2 FAIL (14 households; T3 needs 100). Wald
coverage 63.5% at p = 0.02, n = 50. New calls: 800 conversations,
1,727,847 input and 52,692 output tokens.
