"""Seeded known errors ('canaries') for measuring reviewers (Chapter 58).

A firm can't measure how many real errors its reviewers miss, because
it doesn't know where the real errors are. It can plant known errors in
the queue, indistinguishable from real work, and count how many are
caught. These helpers size the plan and read the result.
"""
import math
import random

from levy.evals.stats import wilson


def estimate(caught, seeded):
    """Catch rate with a 95% Wilson interval."""
    lo, hi = wilson(caught, seeded)
    return {"rate": caught / seeded if seeded else None, "lo": lo, "hi": hi}


def seeds_for_width(p, half_width):
    """Smallest n whose Wilson half-width at rate p is <= half_width."""
    n = 1
    while True:
        k = round(p * n)
        lo, hi = wilson(k, n)
        if (hi - lo) / 2 <= half_width:
            return n
        n += 1


def detect_drop(base, drop, seeds_per_week, weeks=1, alpha=0.05,
                trials=4000, seed=58):
    """Share of simulated periods in which a drop in catch rate from
    base to drop is detected: the Wilson upper bound of the observed
    rate falls below base. Also the false-alarm share when there is no
    drop."""
    rng = random.Random(seed)
    n = seeds_per_week * weeks

    def flagged(p):
        k = sum(rng.random() < p for _ in range(n))
        return wilson(k, n)[1] < base

    hit = sum(flagged(drop) for _ in range(trials)) / trials
    false = sum(flagged(base) for _ in range(trials)) / trials
    return {"n": n, "power": hit, "false_alarm": false}


def plan(items_per_week, share):
    return math.ceil(items_per_week * share)
