"""Lab 62: readiness from records (Chapter 62).

Six people's records, ILLUSTRATIVE, in the form Ashgrove keeps them:
gold returns prepared by hand, seeded errors caught in agent drafts,
false alarms on right drafts, error families named, sign-off seeds,
credential flag and evaluator work. readiness() reports each person's
level and the next gates; seeds_needed() says how many seeds a person
with a given observed catch rate needs before the gate can pass.
Writes lab62_results.json.
Run: python3 -m chapters.ch62_people.lab62
"""
import json
import time
from pathlib import Path

from levy.people.skills import Record, readiness, seeds_needed

HERE = Path(__file__).parent
PEOPLE = [
    Record("Pune A1", {"P1": [19, 20], "P2": [9, 10]}),
    Record("Pune A2", {"P1": [20, 22], "P2": [9, 10], "R1": [33, 36],
                       "R2": [1, 36], "R3": [17, 20]}),
    Record("Pune A3", {"P1": [24, 25], "P2": [9, 10], "R1": [9, 10],
                       "R2": [0, 10], "R3": [8, 10]}),
    Record("US B1", {"P1": [30, 32], "P2": [10, 10], "R1": [38, 40],
                     "R2": [1, 40], "R3": [18, 20], "S1": [37, 40],
                     "S2": [1, 1]}),
    Record("US B2", {"P1": [28, 30], "P2": [9, 10], "R1": [36, 40],
                     "R2": [6, 40], "R3": [16, 20]}),
    Record("US B3", {"P1": [15, 20], "P2": [6, 10], "E1": [12, 12],
                     "E2": [9, 10]}),
]


def main():
    t0 = time.time()
    res = {"people": [readiness(p) for p in PEOPLE]}
    res["seeds_needed"] = {f"{t}@{o}": seeds_needed(t, o)
                           for t, o in ((0.8, 0.9), (0.8, 0.95),
                                        (0.85, 0.95), (0.8, 1.0),
                                        (0.85, 1.0))}
    res["seconds"] = round(time.time() - t0, 3)
    (HERE / "lab62_results.json").write_text(json.dumps(res, indent=1))
    for r in res["people"]:
        print(r["person"], r["level"], r["evaluator"], r["next_gates"],
              [(x["gate"], x.get("lower", x.get("upper")), x["why"])
               for g in r["gates"].values() for x in g if x["why"] !=
               "n 0 < 1"][:9])
    print(res["seeds_needed"], res["seconds"])


if __name__ == "__main__":
    main()
