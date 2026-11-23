"""Experiment 4: two planning questions for Lakeview and Maya.

(a) Maya's 2027 salary mix. Lakeview's 2027 profit before officer pay is
held at the 2026 level (illustrative). For each salary, compute FICA (both
halves), the SIMPLE match, Maya's 2027 federal tax with QBI (Rev. Proc.
2026-35 figures) and Indiana tax at the 2.9% state rate (county tax left
out). (b) Section 179 against bonus depreciation for the 2026 additions:
the federal result is the same, Indiana's is not (Bulletin #118).
Writes plan_results.json.
"""
from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from levy.core.money import D, ZERO, whole_dollars
from levy.entities import qbi
from levy.rules.packs.us_federal import YEARS, regular_tax

from . import books2026 as B

HERE = Path(__file__).parent
HEALTH = B.MAYA_HEALTH * 12
FICA = D("0.0765")
MATCH = D("0.03")
IN_RATE = {2026: D("0.0295"), 2027: D("0.029")}
MACRS7_Y1 = D("0.1429")


def profit_before_officer(out):
    return out["k"]["1 ordinary"] + B.OFFICER * 12 * (1 + FICA + MATCH)


def year2027(P, salary, interest=D(334)):
    ordinary = P - salary * (1 + FICA + MATCH)
    box1 = salary * (1 - MATCH) + HEALTH
    agi = box1 + interest + ordinary - HEALTH
    yp = YEARS[2027]
    std = yp["std"].value["single"]
    before = max(ZERO, agi - std)
    q = qbi.deduction(ordinary - HEALTH, before, joint=False, year=2027)
    ti = max(ZERO, before - q)
    fed = regular_tax(ti, yp["brackets"].value["single"],
                      yp["table_limit"].value)
    fica = whole_dollars(salary * FICA * 2)
    state = whole_dollars(agi * IN_RATE[2027])
    return {"salary": salary, "K-1 ordinary": whole_dollars(ordinary),
            "AGI": whole_dollars(agi), "QBI deduction": q,
            "federal income tax": fed, "FICA both halves": fica,
            "Indiana 2.9%": state, "total tax": fed + fica + state,
            "SIMPLE match": whole_dollars(salary * MATCH)}


def sole_prop2027(P, interest=D(334)):
    """No S election: the same profit as Schedule C. The employer FICA and
    match on Maya's salary disappear; SE tax applies to 92.35% of profit
    (below the 2027 wage base of $192,300). A SEP or SIMPLE contribution
    is left out to keep the comparison on tax alone."""
    profit = P
    net_se = profit * D("0.9235")
    se = whole_dollars(net_se * D("0.153"))
    half = whole_dollars(se / 2)
    agi = profit + interest - half - HEALTH
    yp = YEARS[2027]
    before = max(ZERO, agi - yp["std"].value["single"])
    q = qbi.deduction(profit - half - HEALTH, before, joint=False, year=2027)
    ti = max(ZERO, before - q)
    fed = regular_tax(ti, yp["brackets"].value["single"],
                      yp["table_limit"].value)
    state = whole_dollars(agi * IN_RATE[2027])
    return {"Schedule C profit": whole_dollars(profit),
            "AGI": whole_dollars(agi), "QBI deduction": q,
            "federal income tax": fed, "SE tax": se,
            "Indiana 2.9%": state, "total tax": fed + se + state}


def indiana_179():
    cost = sum((c for _, _, c in B.NEW_ASSETS), ZERO)
    out = {}
    # A: 179 on both (as elected); Indiana allows 25,000
    a_add = cost - D(25000)
    out["A: section 179 on both"] = a_add - whole_dollars(a_add * MACRS7_Y1)
    # B: bonus on both; Indiana adds back the bonus, allows regular MACRS
    out["B: bonus on both"] = cost - whole_dollars(cost * MACRS7_Y1)
    # C: 179 of 25,000, bonus on the rest
    c_add = cost - D(25000)
    out["C: 179 to 25,000, bonus on rest"] = c_add - whole_dollars(
        c_add * MACRS7_Y1)
    return {k: {"Indiana net add-back 2026": v,
                "Indiana tax at 2.95%": whole_dollars(v * IN_RATE[2026])}
            for k, v in out.items()}


def main():
    out, _ = B.run(verbose=False)
    P = profit_before_officer(out)
    rows = [year2027(P, D(s)) for s in (48000, 60000, 72000, 84000, 96000)]
    for r in rows:
        print({k: str(v) for k, v in r.items()})
    ind = indiana_179()
    print(ind)
    sp = sole_prop2027(P)
    print(sp)
    (HERE / "plan_results.json").write_text(json.dumps(
        {"profit_before_officer": str(P), "salary": rows,
         "indiana_179": ind, "sole_prop": sp}, indent=1, default=str))


if __name__ == "__main__":
    main()
