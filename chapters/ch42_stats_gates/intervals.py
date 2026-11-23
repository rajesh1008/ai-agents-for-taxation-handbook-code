"""Experiment 1 (Chapter 42): intervals for the book's small results,
and how often each interval method covers the truth.

HEADLINES are results reported in Chapters 38-41, as (events, n).
COVERAGE simulates 20,000 samples of n = 50 at several true failure
rates (seed 0) and counts how often each 95% interval contains the
true rate.
Run: python3 -m chapters.ch42_stats_gates.intervals
"""
import json
from pathlib import Path

from levy.evals.stats import (clopper_pearson, coverage, n_for_zero_failures,
                              rule_of_three, wald, wilson)

HERE = Path(__file__).parent

HEADLINES = {
    "Ashgrove-51 returns wrong, extract+engine (Ch39)": (0, 51),
    "Desk v2 + guard, failed hand review (Ch38)": (4, 50),
    "Desk v1, failed hand review (Ch38)": (12, 50),
    "Judge grok-4.3, correct answers failed (Ch40)": (0, 81),
    "Intake v2, conversations failed (Ch41)": (20, 56),
    "Desk v3 flag, conversations not held (Ch41)": (0, 28),
}
RATES = [0.02, 0.05, 0.10, 0.20]
METHODS = {"wald": wald, "wilson": wilson, "clopper_pearson": clopper_pearson}


def main():
    out = {"headlines": {}, "coverage_n50": {}, "n_zero_fail": {}}
    for name, (k, n) in HEADLINES.items():
        row = {"k": k, "n": n, "rate": round(k / n, 4)}
        for m, f in METHODS.items():
            lo, hi = f(k, n)
            row[m] = [round(lo, 4), round(hi, 4)]
        if k == 0:
            row["rule_of_three"] = round(rule_of_three(n), 4)
        out["headlines"][name] = row
    for p in RATES:
        out["coverage_n50"][str(p)] = {
            m: round(coverage(f, 50, p), 4) for m, f in METHODS.items()}
    for r in (0.10, 0.05, 0.02, 0.01):
        out["n_zero_fail"][str(r)] = n_for_zero_failures(r)
    (HERE / "intervals_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
