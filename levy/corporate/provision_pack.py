"""Tie-out checks on an income tax provision package (ASC 740,
simplified as in Chapter 12). The package is the workpaper a team
sends to auditors: pretax income by entity, trial-balance balances,
temporary differences, current tax by jurisdiction, the deferred
roll-forward, the current payable roll-forward and the rate
reconciliation. Each check compares two things the package states;
none recomputes the provision from scratch, so a failure names the
pair that disagrees. Rates are the enacted table the team signed off.
"""
from datetime import date
from decimal import Decimal
from typing import Dict, List

from ..core.money import D, ZERO, cents

CHECKS = {
    "P1": "Entity pretax income sums to consolidated pretax per TB",
    "P2": "Each temporary difference's book amount equals the TB balance",
    "P3": "Deferred expense in GL = closing net DTL - opening net DTL",
    "P4": "Foreign current tax = entity pretax x enacted rate",
    "P5": "Total tax expense in GL = current + deferred in GL",
    "P6": "Rate reconciliation: statutory x pretax + items = total",
    "P7": "Payable: opening + current federal - payments = closing",
    "P8": "Every rate used equals the enacted rate table",
    "P9": "FTC claimed <= limit and <= foreign tax paid",
    "P10": "Bonus add-back present only if paid after 2.5 months",
}
TOL = D("1.00")


def _net(diffs, rate):
    tot = ZERO
    for t in diffs:
        diff = D(t["book"]) - D(t["tax"])
        tot += diff * rate if t["kind"] == "asset" else -diff * rate
    return tot


def check(p: Dict) -> List[str]:
    fail = []
    ent = sum(D(v) for v in p["pretax_by_entity"].values())
    if abs(ent - D(p["tb_pretax"])) > TOL:
        fail.append("P1")
    for t in p["closing_diffs"]:
        if abs(D(t["book"]) - D(p["tb"][t["tb_account"]])) > TOL:
            fail.append("P2")
            break
    fed = D(p["rates_used"]["US"])
    move = _net(p["closing_diffs"], fed) - _net(p["opening_diffs"], fed)
    if abs(move - D(p["gl"]["deferred"])) > TOL:
        fail.append("P3")
    for j, ent_name in (("IN", "India"), ("DE", "GmbH")):
        want = D(p["pretax_by_entity"][ent_name]) * D(p["rates_used"][j])
        if abs(want - D(p["current"][j])) > TOL:
            fail.append("P4")
            break
    cur = sum(D(v) for v in p["current"].values())
    if abs(D(p["gl"]["total"]) - (cur + D(p["gl"]["deferred"]))) > TOL \
            or abs(D(p["gl"]["current"]) - cur) > TOL:
        fail.append("P5")
    rec = D(p["tb_pretax"]) * fed + sum(D(a) for _, a in p["rate_rec"])
    if abs(rec - D(p["gl"]["total"])) > TOL:
        fail.append("P6")
    pay = p["payable"]
    if abs(D(pay["opening"]) + D(p["current"]["US"]) - D(pay["payments"])
           - D(pay["closing"])) > TOL:
        fail.append("P7")
    if any(D(p["rates_used"][j]) != D(r)
           for j, r in p["enacted"].items()):
        fail.append("P8")
    f = p["ftc"]
    if D(f["claimed"]) > min(D(f["limit"]), D(f["foreign_tax"])) + TOL:
        fail.append("P9")
    b = p["bonus"]
    late = date.fromisoformat(b["paid"]) > date.fromisoformat(
        b["deadline"])
    if late != bool(b["added_back"]):
        fail.append("P10")
    return fail
