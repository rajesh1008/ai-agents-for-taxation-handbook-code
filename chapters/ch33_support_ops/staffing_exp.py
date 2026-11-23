"""Experiment 1 (no model call): Erlang C against simulation, the
pooling effect, and the staffing curves for Figure 33.3.

    python -m chapters.ch33_support_ops.staffing_exp
"""
import json
from pathlib import Path

from levy.support.erlang import (agents_for, asa, load, occupancy,
                                 service_level)
from levy.support.sim import simulate

from .operation import AHT, TARGET, WITHIN

HERE = Path(__file__).resolve().parent
PEAK = 287  # calls in the 10:30 half-hour
SEEDS = (1, 2, 3, 4, 5)


def pooling(vols=(10, 25, 50, 100, 200, 287, 574)):
    rows = []
    for v in vols:
        n = agents_for(v, AHT, TARGET, WITHIN)
        rows.append({"calls": v, "load": round(load(v, AHT), 1),
                     "agents": n,
                     "occ": round(occupancy(v, AHT, n), 3),
                     "asa": round(asa(v, AHT, n), 1),
                     "sl": round(service_level(v, AHT, n, WITHIN), 3)})
    return rows


def sim_mean(calls, n, **kw):
    r = [simulate(calls, AHT, n, WITHIN, intervals=1000, seed=s,
                  **kw) for s in SEEDS]
    return [round(sum(x[i] for x in r) / len(r), 3) for i in range(3)]


def checks():
    n = agents_for(PEAK, AHT, TARGET, WITHIN)
    cases = [
        ("Erlang C assumptions", PEAK, {}),
        ("handle times less variable (cv 0.5)", PEAK, {"cv": 0.5}),
        ("handle times more variable (cv 1.5)", PEAK, {"cv": 1.5}),
        ("callers hang up (mean patience 5 min)", PEAK,
         {"patience": 300}),
        ("10% more calls than forecast", round(PEAK * 1.1), {}),
        ("10% more calls, callers hang up", round(PEAK * 1.1),
         {"patience": 300}),
    ]
    rows = []
    for name, calls, kw in cases:
        sl, w, ab = sim_mean(calls, n, **kw)
        e_sl = service_level(calls, AHT, n, WITHIN)
        e_asa = asa(calls, AHT, n)
        rows.append({"case": name, "calls": calls, "agents": n,
                     "erlang_sl": round(e_sl, 3),
                     "erlang_asa": (round(e_asa, 1)
                                    if e_asa != float("inf") else None),
                     "sim_sl": sl, "sim_asa": w, "sim_abandon": ab})
    return rows


def curves(ahts=(720, 840, 960), agents=range(115, 166, 5)):
    return {a: [round(service_level(PEAK, a, n, WITHIN), 2)
                for n in agents] for a in ahts}


def run():
    res = {"pooling": pooling(), "checks": checks(),
           "curves": curves(), "agents": list(range(115, 166, 5))}
    (HERE / "staffing_results.json").write_text(
        json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    r = run()
    for k in ("pooling", "checks"):
        for row in r[k]:
            print(row)
    print(r["curves"])
