"""Experiment 1 (Chapter 53): which regimes attach to which flows.

Runs levy.privacy.regimes over the synthetic population and counts
subjects per regime, the regimes per flow, and the regimes considered
and excluded. Subject counts per regime add flows, so a client whose
return is processed in both Indianapolis and Pune counts once per flow
for flow-level regimes and is deduplicated for the per-person count.
Run: python3 -m chapters.ch53_privacy.applicability_exp
"""
import json
from collections import Counter
from pathlib import Path

from chapters.ch53_privacy.population import flows
from levy.privacy.regimes import applicable, exempt

HERE = Path(__file__).parent


def main():
    fl = flows()
    per_regime, combos, rows = Counter(), Counter(), []
    ex = Counter()
    for f, n in fl.items():
        rs = applicable(f)
        names = sorted({f"{r.name} ({r.role})" for r in rs})
        combos[" + ".join(sorted({r.name for r in rs}))] += 1
        for r in rs:
            per_regime[f"{r.name} | {r.role}"] += n
        for r in exempt(f):
            ex[f"{r.name} | {r.basis}"] += n
        rows.append({"flow": [f.subject, f.residence, f.controller,
                              f.processed_in], "n": n,
                     "regimes": names})
    groups = {}
    for f, n in fl.items():
        g = groups.setdefault((f.subject, f.residence, f.controller), {})
        for r in applicable(f):
            k = f"{r.name} | {r.role}"
            g[k] = max(g.get(k, 0), n)
    people = Counter()
    for g in groups.values():
        for k, n in g.items():
            people[k] += n
    most = max(rows, key=lambda r: len(r["regimes"]))
    out = {"flows": len(fl), "subject_rows": sum(fl.values()),
           "per_regime": dict(per_regime),
           "people_per_regime": dict(people),
           "people": sum(max(fl[f] for f in fl
                             if (f.subject, f.residence, f.controller)
                             == k) for k in groups), "excluded": dict(ex),
           "max_regimes_flow": most, "rows": rows}
    for k, v in sorted(people.items()):
        print(f"{v:6d} people {per_regime[k]:6d} rows  {k}")
    print("people", out["people"])
    print("excluded", dict(ex))
    print("most regimes:", most)
    (HERE / "applicability_results.json").write_text(
        json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
