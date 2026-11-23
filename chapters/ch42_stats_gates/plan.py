"""Lab 42 (Chapter 42): how big must the intake evaluation be?

The T3 ceiling asks that the upper end of the 95% Wilson interval on
the failure rate be at most 10%. For a given true failure rate p and
number of independent households n, the chance of clearing it is the
binomial probability of a failure count small enough. Computed exactly,
for one trial per household; repeats of a household add little,
because the household is the unit.
Run: python3 -m chapters.ch42_stats_gates.plan
"""
import json
from pathlib import Path

from scipy.stats import binom

from levy.evals.stats import wilson

HERE = Path(__file__).parent
NS = [14, 50, 100, 150, 200, 300]
PS = [0.02, 0.03, 0.05, 0.07]


def max_failures(n: int, ceiling: float = 0.10) -> int:
    """Largest failure count whose Wilson upper bound is <= ceiling,
    or -1 if even zero failures can't clear it."""
    k = -1
    while k + 1 <= n and 1 - wilson(n - (k + 1), n)[0] <= ceiling:
        k += 1
    return k


def p_clear(n: int, p: float, ceiling: float = 0.10) -> float:
    k = max_failures(n, ceiling)
    return 0.0 if k < 0 else float(binom.cdf(k, n, p))


def main():
    out = {"max_failures": {n: max_failures(n) for n in NS},
           "p_clear": {str(p): {n: round(p_clear(n, p), 3) for n in NS}
                       for p in PS}}
    (HERE / "plan_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
