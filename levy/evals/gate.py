"""Release gates by risk tier (Chapter 42).

A gate reads a candidate's results and a baseline's, both as
{item id: [pass, pass, ...]} over repeated runs, and returns PASS,
HOLD or FAIL with its reasons. Decisions use interval ends, never
point estimates:
- the Wilson upper bound of the candidate's failure rate must not
  exceed the tier's ceiling;
- the paired bootstrap lower bound of (candidate - baseline) must not
  fall below minus the tier's non-inferiority margin;
- every zero-tolerance check must have no failures at all;
- the gate needs the tier's minimum items and runs, or it HOLDs.
HOLD means "not enough evidence either way": run more, or ask a person.
"""
import json
import sys
from dataclasses import dataclass, field
from typing import Dict, List

from levy.evals.stats import paired_bootstrap, wilson

Results = Dict[str, List[bool]]


@dataclass(frozen=True)
class Tier:
    name: str
    what: str
    max_fail_upper: float      # ceiling on the Wilson upper bound
    margin: float              # non-inferiority margin against baseline
    min_items: int
    min_runs: int
    zero_tolerance: tuple = ()


TIERS = {
    "T1": Tier("T1", "internal drafts a person always reviews",
               0.40, 0.10, 30, 1),
    "T2": Tier("T2", "client-facing answers, figures from the engine",
               0.25, 0.05, 50, 3, ("invented_number",)),
    "T3": Tier("T3", "facts that reach a filed return",
               0.10, 0.02, 100, 4, ("invented_value",)),
}


@dataclass
class Decision:
    verdict: str
    reasons: List[str] = field(default_factory=list)
    numbers: Dict = field(default_factory=dict)


def item_fail_upper(cand: Results, draws: int = 10000, seed: int = 0,
                    conf: float = 0.95) -> float:
    """One-sided upper bound on the failure rate, resampling items."""
    import random
    rng = random.Random(seed)
    ids = sorted(cand)
    f = {i: 1 - sum(cand[i]) / len(cand[i]) for i in ids}
    vals = sorted(sum(f[rng.choice(ids)] for _ in ids) / len(ids)
                  for _ in range(draws))
    return vals[int(conf * draws) - 1]


def evaluate(cand: Results, base: Results, tier: str,
             zero_fail: Dict[str, int] = None) -> Decision:
    t = TIERS[tier]
    zero_fail = zero_fail or {}
    runs = min(len(v) for v in cand.values())
    k = sum(sum(v) for v in cand.values())
    n = sum(len(v) for v in cand.values())
    # Runs of one item are correlated, so the Wilson bound over all
    # runs is too narrow when items differ. Take the larger of it and
    # a bootstrap over items.
    fail_hi = max(1 - wilson(k, n)[0], item_fail_upper(cand))
    pb = paired_bootstrap(base, cand)
    nums = {"items": len(cand), "runs": runs, "pass": f"{k}/{n}",
            "fail_upper": round(fail_hi, 4),
            "diff": round(pb["diff"], 4), "diff_lo": round(pb["lo"], 4),
            "diff_hi": round(pb["hi"], 4)}
    fails, holds = [], []
    for c in t.zero_tolerance:
        if zero_fail.get(c, 0):
            fails.append(f"{c}: {zero_fail[c]} failure(s), tolerance 0")
    if fail_hi > t.max_fail_upper:
        fails.append(f"failure rate could be {fail_hi:.1%}, ceiling "
                     f"{t.max_fail_upper:.0%}")
    if pb["lo"] < -t.margin:
        if pb["diff"] < -t.margin:
            fails.append(f"worse than baseline by {-pb['diff']:.1%}")
        else:
            holds.append(f"could be worse than baseline by "
                         f"{-pb['lo']:.1%}, margin {t.margin:.0%}")
    if len(cand) < t.min_items:
        holds.append(f"{len(cand)} items, tier needs {t.min_items}")
    if runs < t.min_runs:
        holds.append(f"{runs} run(s), tier needs {t.min_runs}")
    if fails:
        return Decision("FAIL", fails + holds, nums)
    if holds:
        return Decision("HOLD", holds, nums)
    return Decision("PASS", ["all conditions met"], nums)


def main(argv=None):
    """python3 -m levy.evals.gate CAND.json BASE.json TIER
    Each file maps item ids to lists of booleans. Exit 0 on PASS,
    1 on FAIL, 2 on HOLD, so CI can tell them apart."""
    a = argv or sys.argv[1:]
    cand = json.loads(open(a[0]).read())
    base = json.loads(open(a[1]).read())
    d = evaluate(cand, base, a[2])
    print(json.dumps({"verdict": d.verdict, "reasons": d.reasons,
                      **d.numbers}, indent=1))
    return {"PASS": 0, "FAIL": 1, "HOLD": 2}[d.verdict]


if __name__ == "__main__":
    sys.exit(main())
