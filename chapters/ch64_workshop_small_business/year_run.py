"""Run Lakeview's 2026 year-end controls before and after the fixes.

Evidence is built from sources outside the books (Square/Shopify tax
reports behind the ST-103s, Gusto's W-2s and liability report, the
lender's statement, the fixed-asset register, Maya's signed answers,
Chapter 10's closing basis). Writes year_results.json.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from levy.core.money import D, ZERO
from levy.close.yearend import run_all
from levy.ledger.taxmap import gaps

from . import books2026 as B

HERE = Path(__file__).parent


def evidence():
    st = [round((round(64500 * 1.04 * s) + round(14500 * 1.04 * s))
                * 0.07 * 0.55) for s in B.SEASON]
    wages = sum(round(24800 * 1.03 * (0.9 + 0.1 * s)) for s in B.SEASON)
    sheet = defaultdict(lambda: ZERO)
    for _, a, v in B.ASK_RESOLVED:
        sheet[a] += v
    w2 = B.maya_w2(None)
    return {
        "st103_total": D(sum(st)), "st103_december": D(st[-1]),
        "payroll_liability_report": D("4210.00"),
        "lender_balance": D("15300.00"),
        "w3_box5": D(wages) + B.OFFICER * 12,
        "w2": {"Maya Torres": {"box1": w2["box1"], "box5": w2["box5"],
                               "deferrals": w2["box5"] * D("0.03")}},
        "shareholder_premiums": {"Maya Torres": B.MAYA_HEALTH * 12},
        "register_additions": sum((c for _, _, c in B.NEW_ASSETS), ZERO),
        "register_179": sum((c for _, _, c in B.NEW_ASSETS), ZERO),
        "answer_sheet": dict(sheet),
        "prior_closing_basis": B.OPENING_BASIS_2026,
        "contributions": B.STALE_STAX,
        "supplier_credit": D("14980.00") - B.SYSCO_DRAWN,
        "special_orders": {"INV-2026-118": D("21400.00")},
        "prior_revenue": {"4000": D(774000), "4010": D(174000),
                          "4020": D(117600)},
    }


def context(led, faults=(), fixes=True):
    lines, k = B.return_1120s(led, faults, fixes)
    opening = B.OPENING_BASIS_2026 + (B.STALE_STAX if fixes else ZERO)
    if "F_BASIS_OPENING" in faults:
        opening = D("48000") + B.STALE_STAX
    from levy.entities.k1 import s_corp_stock_basis
    m = B.maps()
    if "F_MAPPING" in faults:
        from dataclasses import replace
        m["6145"] = replace(m["6145"], approved_by="", approved_on=None)
    return {"start": B.FY0, "end": B.FY1, "k": k, "lines": lines,
            "opening_basis": opening,
            "basis": s_corp_stock_basis(opening, k),
            "gaps": gaps(led, m, B.FY0, B.FY1)}


def check(faults=(), fixes=True, ev=None, only=None):
    led = B.ledger(faults, fixes)
    ev = ev or evidence()
    ev = dict(ev)
    if not fixes:
        ev["contributions"] = ZERO
    if fixes:
        w = dict(ev["w2"]["Maya Torres"])
        w["box1"] = B.maya_w2(None, corrected=True)["box1"]
        ev["w2"] = {"Maya Torres": w}
    return run_all(led, ev, context(led, faults, fixes), only)


def main():
    before = check(fixes=False)
    after = check(fixes=True)
    out, _ = B.run(verbose=False)
    res = {"before": [f.__dict__ for f in before],
           "after": [f.__dict__ for f in after],
           "k": out["k"], "lines": out["lines"],
           "basis_closing": out["basis"].closing,
           "basis_steps": out["basis"].steps,
           "net_income": out["net_income"],
           "maya_as_drafted": out["maya_as_drafted"],
           "maya_corrected": out["maya_corrected"],
           "balances": out["balances"]}
    for f in before:
        print("BEFORE", f.control, f.code, f.message, f.amount)
    for f in after:
        print("AFTER ", f.control, f.code, f.message, f.amount)
    (HERE / "year_results.json").write_text(
        json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
