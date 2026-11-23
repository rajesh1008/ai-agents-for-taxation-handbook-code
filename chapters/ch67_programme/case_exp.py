"""Experiment 3: the business case, commercial arithmetic first.

Halvorsen's North America and India tax function, as an inventory of
recurring work in hours a year by site (Grace's estimates from discovery,
illustrative), with a loaded cost per hour by site (illustrative). Each
phase of the programme addresses part of some tasks; the share of the
addressed hours that is freed comes from Chapter 56's planning figures
(Table 56.7: preparer minutes per return 95 in 2027 and 38 in 2028, a
60% reduction; reviewer minutes 30 and 24, 20%), applied to
extraction-and-reconciliation work and review work respectively.
Costs are Ashgrove's fees, Halvorsen's own hours and running costs
(illustrative; model spend from Chapter 56 is negligible at this
volume and is included at its measured order of magnitude).

Reports freed hours, full-time equivalents, value, cumulative cash and
payback by month, the CFO's twenty per cent against what the arithmetic
supports, and a tornado: each assumption moved 30% either way.
No model calls. Writes case_results.json.
"""
from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).parent
FTE_HOURS = 1700
RATE = {"GR": 70.0, "PUNE": 22.0, "STG": 65.0}          # EUR per hour
# task: (site, hours a year)
TASKS = {
    "US provision and ASC 740": ("GR", 1200),
    "US federal and state returns": ("GR", 1500),
    "US sales and use tax": ("GR", 1400),
    "US payroll tax": ("GR", 400),
    "Intercompany reconciliation": ("GR", 300),
    "US notices and audits": ("GR", 600),
    "TP and international": ("GR", 800),
    "India TDS": ("PUNE", 2600),
    "India GST": ("PUNE", 1800),
    "India return and advance tax": ("PUNE", 900),
    "India Form 48 and TP": ("PUNE", 500),
    "India notices": ("PUNE", 400),
    "German VAT returns": ("STG", 1600),
    "German corporate and trade tax": ("STG", 800),
    "German wage tax": ("STG", 300),
    "Group filing calendar": ("STG", 100),
}
EVIDENCE = {"prep": 0.60, "review": 0.20}     # Ch56 planning figures
# phase: start month, fee, internal hours, run cost per month, and the
# tasks it addresses: task -> (share of the task's hours addressed, kind)
PHASES = {
    "P03 GST reconciliation": dict(
        start=2, fee=45000, internal=120, run=300,
        tasks={"India GST": (0.11, "prep")}),     # two days a month
    "P02 TDS statements": dict(
        start=1, fee=60000, internal=200, run=400,
        tasks={"India TDS": (0.43, "prep")}),     # 2 people x 4 months
    "P01 Intercompany tie": dict(
        start=7, fee=50000, internal=160, run=300,
        tasks={"Intercompany reconciliation": (0.80, "prep"),
               "US provision and ASC 740": (0.15, "review")}),
    "P04 Calendar and register": dict(
        start=7, fee=20000, internal=60, run=100,
        tasks={"Group filing calendar": (0.70, "prep")}),
    "P05 Exemption certificates": dict(
        start=10, fee=35000, internal=120, run=200,
        tasks={"US sales and use tax": (0.30, "prep")}),
    "P09 German VAT review": dict(
        start=13, fee=55000, internal=200, run=300,
        tasks={"German VAT returns": (0.40, "prep")}),
}
RAMP = 3            # months from a phase's start to full effect
HORIZON = 36
ASSUME = {"rate": 1.0, "share": 1.0, "reduction": 1.0, "fee": 1.0,
          "adoption": 0.8, "avoided_hire_from": None}
HIRE_COST = 70.0 * FTE_HOURS / 12      # one Grand Rapids hire, per month


def freed_per_month(phase, a):
    out = 0.0
    for task, (share, kind) in phase["tasks"].items():
        site, hours = TASKS[task]
        out += (hours * share * a["share"] * EVIDENCE[kind]
                * a["reduction"] * a["adoption"]) / 12 * \
            RATE[site] * a["rate"]
    return out


def hours_per_year(phase, a):
    return sum(TASKS[t][1] * s * a["share"] * EVIDENCE[k] * a["reduction"]
               * a["adoption"] for t, (s, k) in phase["tasks"].items())


def cash(a=ASSUME):
    month, cum, out = None, 0.0, []
    for m in range(1, HORIZON + 1):
        flow = 0.0
        for p in PHASES.values():
            avg = RATE_AVG(p)
            if m == p["start"]:
                flow -= p["fee"] * a["fee"] + p["internal"] * avg
            if m >= p["start"]:
                flow -= p["run"]
                ramp = min(1.0, (m - p["start"] + 1) / RAMP)
                flow += freed_per_month(p, a) * ramp
        if a.get("avoided_hire_from") and m >= a["avoided_hire_from"]:
            flow += HIRE_COST
        cum += flow
        out.append(round(cum))
        if month is None and cum >= 0 and m > 1:
            month = m
    return out, month


def RATE_AVG(p):
    sites = [TASKS[t][0] for t in p["tasks"]]
    return sum(RATE[s] for s in sites) / len(sites)


def summary(a=ASSUME):
    cum, payback = cash(a)
    hours = {n: round(hours_per_year(p, a)) for n, p in PHASES.items()}
    total_h = sum(hours.values())
    team = sum(h for _, h in TASKS.values())
    y1 = sum(p["fee"] * a["fee"] + p["internal"] * RATE_AVG(p)
             for p in PHASES.values() if p["start"] <= 12)
    return {"hours_freed_full_run": hours, "total_hours": total_h,
            "fte": round(total_h / FTE_HOURS, 2),
            "team_hours": team, "team_fte": round(team / FTE_HOURS, 1),
            "share_of_team": round(total_h / team, 3),
            "cfo_target_fte": round(0.2 * team / FTE_HOURS, 2),
            "year1_spend": round(y1), "payback_month": payback,
            "cum_36": cum[-1], "cum_12": cum[11], "cum_24": cum[23]}


def tornado():
    base = summary()["cum_36"]
    rows = []
    for k in ("rate", "share", "reduction", "fee", "adoption"):
        lo, hi = deepcopy(ASSUME), deepcopy(ASSUME)
        lo[k] *= 0.7
        hi[k] = min(1.0, hi[k] * 1.3) if k == "adoption" else hi[k] * 1.3
        rows.append({"assumption": k, "low": summary(lo)["cum_36"] - base,
                     "high": summary(hi)["cum_36"] - base})
    return sorted(rows, key=lambda r: -abs(r["high"] - r["low"]))


def first_pilot_alone(a=ASSUME):
    out = {}
    for name in ("P02 TDS statements", "P03 GST reconciliation"):
        p = PHASES[name]
        yearly = freed_per_month(p, a) * 12 - p["run"] * 12
        cost = p["fee"] * a["fee"] + p["internal"] * RATE["PUNE"]
        out[name] = {"hours": round(hours_per_year(p, a)),
                     "value_per_year": round(yearly), "cost": round(cost),
                     "payback_years": round(cost / yearly, 1)
                     if yearly > 0 else None}
    return out


def ingrid_check():
    """The CFO's two corrections: Grand Rapids EUR 78 an hour, Pune TDS
    3,000 hours. Run on copies, so the module's figures are unchanged."""
    rate, tasks = dict(RATE), dict(TASKS)
    try:
        RATE["GR"] = 78.0
        TASKS["India TDS"] = ("PUNE", 3000)
        r = summary()
    finally:
        RATE.clear(); RATE.update(rate)
        TASKS.clear(); TASKS.update(tasks)
    return {k: r[k] for k in ("fte", "payback_month", "cum_36")}


def main():
    scen = {}
    for name, ch in {"hours only": {},
                     "fees halved": {"fee": 0.5},
                     "avoided hire from month 13":
                         {"avoided_hire_from": 13},
                     "both": {"fee": 0.5, "avoided_hire_from": 13}}.items():
        a = dict(ASSUME, **ch)
        r = summary(a)
        scen[name] = {k: r[k] for k in ("payback_month", "cum_12",
                                        "cum_24", "cum_36")}
    out = {"summary": summary(), "scenarios": scen,
           "ingrid_check": ingrid_check(), "tornado": tornado(),
           "first_pilot_alone": first_pilot_alone(),
           "assumptions": {"rate": RATE, "tasks": TASKS,
                           "evidence": EVIDENCE, "ramp_months": RAMP,
                           "adoption": ASSUME["adoption"]}}
    print(json.dumps({k: out[k] for k in
                      ("summary", "scenarios", "tornado",
                       "first_pilot_alone")},
                     indent=1))
    (HERE / "case_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    main()
