"""Experiment 2: which first pilot, and how sure are we?

Ranks Halvorsen's twelve candidates three ways: (1) Chapter 5's value x
feasibility alone; (2) with Chapter 67's first-pilot rules (do-first
quadrant, checkable, at least 100 units in ninety days, no blocker, not
advice or representation); (3) the same rules under uncertainty: 10,000
draws in which every score moves by -1, 0 or +1 with equal chance
(clipped to 1-5) and every unit count by a factor between 0.5 and 1.5.
Reports how often each candidate is the first pilot. No model calls.
Writes pilot_results.json.
"""
from __future__ import annotations

import json
import random
from dataclasses import replace
from pathlib import Path

from .pilots import CANDIDATES, Candidate, eligible

HERE = Path(__file__).parent
FIELDS = ("volume", "effort", "error_cost", "determinism", "judgement",
          "data_ready", "risk")


def score(c):
    return c.op.value * c.op.feasibility


def pick(cands):
    ok = [c for c in cands if all(eligible(c).values())]
    return max(ok, key=score) if ok else None


def jitter(c: Candidate, rng):
    kw = {f: min(5, max(1, getattr(c.op, f) + rng.choice((-1, 0, 1))))
          for f in FIELDS}
    return Candidate(replace(c.op, **kw),
                     int(c.units_90d * rng.uniform(0.5, 1.5)), c.blockers)


def main(draws=10000, seed=67, write=True):
    plain = sorted(CANDIDATES, key=lambda c: -score(c))
    rows = []
    for c in plain:
        e = eligible(c)
        rows.append({"id": c.op.id, "name": c.op.name,
                     "value": c.op.value, "feasibility": c.op.feasibility,
                     "score": round(score(c), 2), "units_90d": c.units_90d,
                     "fails": [k for k, v in e.items() if not v]})
    rng = random.Random(seed)
    wins, top2 = {}, {}
    for _ in range(draws):
        js = [jitter(c, rng) for c in CANDIDATES]
        ok = sorted([c for c in js if all(eligible(c).values())],
                    key=lambda c: -score(c))
        if ok:
            wins[ok[0].op.id] = wins.get(ok[0].op.id, 0) + 1
            for c in ok[:2]:
                top2[c.op.id] = top2.get(c.op.id, 0) + 1
    out = {"ranked": rows, "pick": pick(CANDIDATES).op.id,
           "draws": draws,
           "p_first": {k: round(v / draws, 3) for k, v in
                       sorted(wins.items(), key=lambda x: -x[1])},
           "p_top2": {k: round(v / draws, 3) for k, v in
                      sorted(top2.items(), key=lambda x: -x[1])},
           "none_eligible": round(1 - sum(wins.values()) / draws, 3)}
    for r in rows:
        print(r["id"], r["score"], r["fails"], r["name"])
    print("pick", out["pick"], out["p_first"], out["p_top2"],
          out["none_eligible"])
    if write:
        (HERE / "pilot_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    main()
