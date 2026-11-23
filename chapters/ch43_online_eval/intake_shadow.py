"""Shadow intake: the comparator and the evidence it must collect
(Chapter 43).

In the pilot the intake agent interviews alongside the preparer's own
intake call; the preparer's record is what the return uses, and the
agent's record is compared with it field by field. Before any client
is involved, the comparator is dry-run on Chapter 41's v2 interviews
(simulated households, four trials each), with the households' gold
standing in for the preparer's record.

Online evidence has one run per household: a real client cannot be
interviewed four times. So T3's "four runs" cannot be met online,
and the online gate counts households, one run each. needed() gives
the smallest number of households for the Wilson upper bound on the
household failure rate to clear T3's ceiling, by failures seen.
Writes intake_shadow_results.json. No model calls.
Run: python3 -m chapters.ch43_online_eval.intake_shadow
"""
import json
from collections import defaultdict
from pathlib import Path

from levy.evals.gate import TIERS
from levy.evals.stats import wilson

HERE = Path(__file__).parent
CH41 = HERE.parent / "ch41_trajectories"


def field_class(name: str) -> str:
    return name.split(".")[1] if "." in name else name


def compare(rows):
    agree = defaultdict(lambda: [0, 0])
    house = defaultdict(list)
    for r in rows:
        for f, ok in r["score"]["facts"].items():
            c = field_class(f)
            agree[c][0] += bool(ok)
            agree[c][1] += 1
        house[r["household"]].append(all(r["score"]["facts"].values()))
    return ({c: {"agree": a, "n": n, "rate": round(a / n, 3)}
             for c, (a, n) in sorted(agree.items())},
            {h: sum(v) for h, v in sorted(house.items())})


def needed(tier: str = "T3", max_fail: int = 5):
    ceiling = TIERS[tier].max_fail_upper
    out = {}
    for k in range(max_fail + 1):
        n = max(k, 1)
        while 1 - wilson(n - k, n)[0] > ceiling:
            n += 1
        out[k] = n
    return out


def main():
    rows = [json.loads(x) for x in
            (CH41 / "traj_runs.jsonl").read_text().splitlines()]
    v2 = [r for r in rows if r["arm"] == "v2" and not r["voice"]]
    fields, houses = compare(v2)
    out = {"fields": fields, "households_all_facts_right_of_4": houses,
           "needed_T3": needed("T3"), "needed_T2": needed("T2"),
           "min_items_T3": TIERS["T3"].min_items}
    (HERE / "intake_shadow_results.json").write_text(
        json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
