"""Experiment 2: inject one fault at a time into Lakeview's fixed 2026
books and see which year-end controls raise a finding they did not raise
on the clean books. A catch is a new finding code; a changed amount on a
flag already explained (the wholesale analytic) does not count, because
a reviewer who has accepted the flag once tends to accept it again.

Writes faults_results.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from levy.core.money import D
from levy.close.yearend import CONTROLS

from . import books2026 as B
from .year_run import check, evidence

HERE = Path(__file__).parent

FAULTS = {
    "F_STAX_REVENUE": "sales tax collected booked as retail sales",
    "F_DEC_DEPOSIT": "December payroll tax deposit not made",
    "F_LOAN_AS_INCOME": "equipment advance booked as wholesale sales",
    "F_OVEN_EXPENSED": "second oven expensed to repairs",
    "F_PERSONAL_IN_COGS": "Maya's personal purchases coded to ingredients",
    "F_PREPAID_EXPENSED": "Sysco's year of prepayment expensed in full",
    "F_179_PAGE1": "section 179 claimed on page 1 as depreciation",
    "F_MEALS_FULL": "meals deducted in full",
    "F_MAPPING": "new account 6145 used without an approved mapping",
    "F_BASIS_OPENING": "opening basis taken from 2025's opening",
    "F_CATERING_OFFBOOKS": "wedding catering cheque never deposited in books",
    "F_HEALTH_W2": "Maya's premiums left out of W-2 box 1",
    "F_STALE_UNFIXED": "stale $5,875 sales tax liability left in place",
}


NEW = {"liability_roll", "shareholder_benefits", "answer_sheet", "order_tie"}


def run_fault(f):
    ev = evidence()
    if f in ("F_HEALTH_W2", "F_STALE_UNFIXED"):
        return check(fixes=False, ev=ev)
    return check(faults=(f,), ev=ev)


def maya_tax(f):
    if f in ("F_HEALTH_W2", "F_STALE_UNFIXED", "F_MAPPING",
             "F_BASIS_OPENING", "F_DEC_DEPOSIT"):
        out, _ = B.run(verbose=False, fixes=(f != "F_HEALTH_W2"))
        key = "maya_as_drafted" if f == "F_HEALTH_W2" else "maya_corrected"
        return out[key]["tax"]
    out, _ = B.run(verbose=False, faults=(f,))
    return out["maya_corrected"]["tax"]


def main():
    clean = {x.code for x in check()}
    base_tax = B.run(verbose=False)[0]["maya_corrected"]["tax"]
    rows = []
    for f, what in FAULTS.items():
        found = run_fault(f)
        new = [x for x in found if x.code not in clean]
        if f == "F_HEALTH_W2":
            new = [x for x in found if x.code == "2PCT"]
        if f == "F_STALE_UNFIXED":
            new = [x for x in found if x.code == "LIAB-2100"]
        by = sorted({x.control for x in new})
        dt = maya_tax(f) - base_tax
        rows.append({"fault": f, "what": what, "caught_by": by,
                     "findings": [x.message for x in new],
                     "maya_tax_effect": str(dt)})
        print(f"{f:20} {str(dt):>7} {by}")
    per = {c: sum(c in r["caught_by"] for r in rows) for c in CONTROLS}
    res = {"rows": rows, "per_control": per,
           "caught": sum(bool(r["caught_by"]) for r in rows),
           "single": sum(len(r["caught_by"]) == 1 for r in rows),
           "n": len(rows), "base_tax": str(base_tax)}
    res["new_in_ch64"] = sorted(NEW)
    res["escape_older_controls"] = [r["fault"] for r in rows
                                    if not set(r["caught_by"]) - NEW]
    print(per, res["caught"], res["single"], res["escape_older_controls"])
    (HERE / "faults_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
