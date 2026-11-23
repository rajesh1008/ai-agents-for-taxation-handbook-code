"""Form 941 from a pay register, and the tie-outs an agent runs before filing (Chapter 31).

Sources (Instructions for Form 941 (03/2026), retrieved 16 Nov 2026 IST; saved in
chapters/ch31_payroll_agents/sources/us_i941_2026_extract.txt):
- Line 1: employees on the payroll for the pay period including 12 March, June,
  September or December.
- Lines 5a and 5b at 12.4%, 5c at 2.9%, 5d at 0.9%; social security stops at the wage
  base (2027: $192,300, SSA).
- Line 7: fractions of cents, the employee share actually withheld less the employee
  share at statutory rates on the totals.
- Line 16 (monthly depositor): liability by the month wages were paid; the total must
  equal line 12.
- Form 941 is due by the last day of the month after the quarter (IRC 7503 applies).
- The IRS reconciles the four quarters with Form W-3: federal income tax withheld,
  social security wages, social security tips, Medicare wages and tips.
Credits (line 11), sick pay (line 8) and uncollected tip tax (line 9) are out of scope.
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Dict, List

from levy.calendar.deadlines import next_business_day
from levy.core.money import D, ZERO, cents

SS, MED, ADDL = D("0.124"), D("0.029"), D("0.009")
SS_BASE = {2026: D(184500), 2027: D(192300)}
ADDL_THRESHOLD = D(200000)


@dataclass(frozen=True)
class PayLine:
    employee: str
    pay_date: date
    period_start: date
    period_end: date
    wages: Decimal
    tips: Decimal
    fit: Decimal
    ss_ee: Decimal
    med_ee: Decimal
    addl_ee: Decimal = ZERO


def due_date(year: int, quarter: int) -> date:
    month_after = {1: 4, 2: 7, 3: 10, 4: 1}[quarter]
    y = year + 1 if quarter == 4 else year
    last = {1: 31, 4: 30, 7: 31, 10: 31}[month_after]
    return next_business_day(date(y, month_after, last))


def form941(register: List[PayLine], year: int, quarter: int,
            ytd_before: Dict[str, Decimal], deposits: Decimal = ZERO) -> dict:
    """ytd_before: each employee's wages+tips paid earlier in the year (for the bases)."""
    months = {1: (1, 2, 3), 2: (4, 5, 6), 3: (7, 8, 9), 4: (10, 11, 12)}[quarter]
    twelfth = date(year, months[2], 12)
    base = SS_BASE[year]
    ytd = defaultdict(lambda: ZERO, {k: D(v) for k, v in ytd_before.items()})
    L = defaultdict(lambda: ZERO)
    month_liab = defaultdict(lambda: ZERO)
    on_12th = set()
    for p in sorted(register, key=lambda x: (x.pay_date, x.employee)):
        if p.period_start <= twelfth <= p.period_end:
            on_12th.add(p.employee)
        pay = p.wages + p.tips
        room = max(ZERO, base - ytd[p.employee])
        ss_w = min(p.wages, room)
        ss_t = min(p.tips, max(ZERO, room - ss_w))
        over = max(ZERO, ytd[p.employee] + pay - max(ADDL_THRESHOLD, ytd[p.employee]))
        ytd[p.employee] += pay
        L["2"] += pay
        L["3"] += p.fit
        L["5a"] += ss_w
        L["5b"] += ss_t
        L["5c"] += pay
        L["5d"] += over
        L["ee_withheld"] += p.ss_ee + p.med_ee + p.addl_ee
        er = cents((ss_w + ss_t) * SS / 2) + cents(pay * MED / 2)
        month_liab[p.pay_date.month] += p.fit + p.ss_ee + p.med_ee + p.addl_ee + er
    out = {"1": len(on_12th), "2": L["2"], "3": L["3"],
           "5a": L["5a"], "5a tax": cents(L["5a"] * SS),
           "5b": L["5b"], "5b tax": cents(L["5b"] * SS),
           "5c": L["5c"], "5c tax": cents(L["5c"] * MED),
           "5d": L["5d"], "5d tax": cents(L["5d"] * ADDL)}
    out["5e"] = out["5a tax"] + out["5b tax"] + out["5c tax"] + out["5d tax"]
    out["6"] = out["3"] + out["5e"]
    ee_statutory = cents(out["5a tax"] / 2) + cents(out["5b tax"] / 2) + \
        cents(out["5c tax"] / 2) + out["5d tax"]
    out["7"] = L["ee_withheld"] - ee_statutory
    out["10"] = out["6"] + out["7"]
    out["12"] = out["10"]
    out["13"] = D(deposits)
    out["14"] = max(ZERO, out["12"] - out["13"])
    out["15"] = max(ZERO, out["13"] - out["12"])
    m = [month_liab[x] for x in months]
    # Per-check employer shares can differ from line 5e by fractions of a cent in
    # total. Line 16 must equal line 12, so Levy puts the residue in the last month
    # with wages (the quarter's last pay date), and reports it.
    last = max((i for i, x in enumerate(m) if x), default=2)
    out["16 residue"] = out["12"] - sum(m, ZERO)
    m[last] += out["16 residue"]
    out["16 months"] = m
    out["16 total"] = sum(m, ZERO)
    out["due"] = due_date(year, quarter)
    return out


def tie_out(draft: dict, engine: dict, keys=("1", "2", "3", "5a", "5b", "5c", "5d", "5e",
                                              "6", "7", "10", "12", "13", "14")) -> List[str]:
    """Every line where a prepared return differs from the engine's, plus internal checks."""
    diffs = [f"line {k}: return {draft.get(k)} vs engine {engine[k]}"
             for k in keys if D(draft.get(k, 0)) != D(engine[k])]
    months = [D(x) for x in draft.get("16 months", [])]
    for i, (a, b) in enumerate(zip(months, engine.get("16 months", []))):
        if a != D(b):
            diffs.append(f"line 16 month {i + 1}: return {a} vs engine {b}")
    if months and sum(months, ZERO) != D(draft.get("12", 0)):
        diffs.append(f"line 16 total {sum(months, ZERO)} does not equal line 12 "
                     f"{draft.get('12')}")
    return diffs


def deposit_due_monthly(pay_month: date) -> date:
    """Monthly schedule depositor: by the 15th of the following month (Pub. 15)."""
    y, m = (pay_month.year + 1, 1) if pay_month.month == 12 else (pay_month.year,
                                                                   pay_month.month + 1)
    return next_business_day(date(y, m, 15))


def deposit_check(liabilities: Dict[int, Decimal], deposits: List[tuple],
                  year: int) -> List[dict]:
    """deposits: (date, amount, for_month). Returns one row per month: due, paid, late days."""
    rows = []
    for month, owed in sorted(liabilities.items()):
        due = deposit_due_monthly(date(year, month, 1))
        paid = [(d, D(a)) for d, a, fm in deposits if fm == month]
        total = sum((a for _, a in paid), ZERO)
        last = max((d for d, _ in paid), default=None)
        rows.append({"month": month, "owed": D(owed), "paid": total, "due": due,
                     "last_paid": last, "short": max(ZERO, D(owed) - total),
                     "days_late": max(0, (last - due).days) if last else None})
    return rows


def w3_from_941s(quarters: List[dict]) -> dict:
    """The four amounts the IRS reconciles between the 941s and the W-3."""
    return {"W-3 box 2 (federal income tax withheld)": sum((q["3"] for q in quarters), ZERO),
            "W-3 box 3 (social security wages)": sum((q["5a"] for q in quarters), ZERO),
            "W-3 box 7 (social security tips)": sum((q["5b"] for q in quarters), ZERO),
            "W-3 box 5 (Medicare wages and tips)": sum((q["5c"] for q in quarters), ZERO)}
