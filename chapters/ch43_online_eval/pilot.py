"""Designing the season pilot: the peeking problem (Chapter 43).

The pilot reviews the desk's shadow drafts every week. If the team
checks the T2 ceiling each Monday and stops the first week the bound
clears it, the chance of passing a desk whose true failure rate sits
exactly on the ceiling is no longer the 2.5% a single one-sided look
allows. This simulation measures how much it grows, and two fixes:
- look once, at the end of the pilot;
- look every week, but at a stricter confidence (Bonferroni: the 5%
  two-sided error split across the six looks);
- look twice, at weeks 3 and 6, with the error split between the two
  looks (Ashgrove's choice).
Plan parameters (Ashgrove's choice for the pilot, not measurements):
six weeks, 40 reviewed drafts a week, T2 ceiling 0.25.
Writes pilot_results.json. Pure simulation; no model calls.
Run: python3 -m chapters.ch43_online_eval.pilot
"""
import json
import random
from pathlib import Path

from levy.evals.stats import wilson

HERE = Path(__file__).parent
WEEKS, PER_WEEK, CEILING = 6, 40, 0.25
LOOKS = (3, 6)


def trial(p_fail, rule, rng):
    fails = n = 0
    for w in range(1, WEEKS + 1):
        fails += sum(rng.random() < p_fail for _ in range(PER_WEEK))
        n += PER_WEEK
        if rule == "end" and w < WEEKS:
            continue
        if rule == "two_looks" and w not in LOOKS:
            continue
        conf = {"bonferroni": 1 - 0.05 / WEEKS,
                "two_looks": 1 - 0.05 / len(LOOKS)}.get(rule, 0.95)
        if wilson(fails, n, conf)[1] <= CEILING:
            return True, w
    return False, None


def p_pass(p_fail, rule, sims=20000, seed=43):
    rng = random.Random(seed)
    res = [trial(p_fail, rule, rng) for _ in range(sims)]
    weeks = [w for ok, w in res if ok]
    return {"p_pass": sum(ok for ok, _ in res) / sims,
            "mean_week": (sum(weeks) / len(weeks)) if weeks else None}


def p_chart(p_bar, n):
    """Three-sigma limits for a weekly failure rate on n drafts."""
    h = 3 * (p_bar * (1 - p_bar) / n) ** 0.5
    return max(0.0, p_bar - h), min(1.0, p_bar + h)


def main():
    out = {"weeks": WEEKS, "per_week": PER_WEEK, "ceiling": CEILING,
           "sims": {}}
    for p in (0.10, 0.15, 0.20, 0.25, 0.30):
        out["sims"][str(p)] = {r: p_pass(p, r) for r in
                               ("weekly", "end", "bonferroni",
                                "two_looks")}
    (HERE / "pilot_results.json").write_text(json.dumps(out, indent=1))
    for p, v in out["sims"].items():
        print(p, {r: round(x["p_pass"], 4) for r, x in v.items()})


if __name__ == "__main__":
    main()
