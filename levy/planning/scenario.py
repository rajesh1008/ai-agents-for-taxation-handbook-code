"""Sole proprietor vs S corporation for one owner, by tax year, with a split year.

Chapter 10's `levy.entities.compare` answered the question for 2025. This module
asks it for any year that has a federal rule pack (2025-2027), and adds the case
Chapter 29 needs: an S election effective part-way through the year, so that the
first months are Schedule C and the rest is Form 1120-S.

Federal only. Married filing jointly, standard deduction, the spouse's W-2 wages,
child tax credit. QBI below the threshold only (raises OutOfScope above it).
Every assumption is a field of `Assumptions` and is printed with the result.
Left out, and said so: state and local tax, retirement plans, health insurance,
Additional Medicare Tax, Social Security benefits, the sale of the business.
"""
from dataclasses import dataclass, asdict
from decimal import Decimal
from typing import Dict, Optional

from ..core.money import D, ZERO, cents, whole_dollars
from ..entities import qbi
from ..entities.selfemp import se_tax, SS_WAGE_BASE
from ..rules.packs.us_federal import YEARS, regular_tax

CTC = {2025: D(2200), 2026: D(2200), 2027: D(2300)}   # Pub. L. 119-21; RP 2026-35 s.3.05
FUTA_NET = D(42)                                        # 0.6% x $7,000 after full credit


@dataclass
class Assumptions:
    year: int = 2027
    profit: Decimal = D(138000)       # business profit before any owner pay, full year
    salary: Decimal = D(58000)        # annual reasonable salary while an S corporation
    s_months: int = 12                # months of the year as an S corporation (0-12)
    spouse_wages: Decimal = D(0)
    children: int = 0
    suta_rate: Decimal = D("0.025")
    suta_base: Decimal = D(9500)
    s_corp_extra_cost: Decimal = D(2400)    # payroll service + 1120-S, per year
    s_profit: Optional[Decimal] = None  # profit earned in the S months; None = pro rata

    def show(self) -> Dict[str, str]:
        return {k: str(v) for k, v in asdict(self).items()}


def _half_fica(wages: Decimal, year: int) -> Decimal:
    return cents(min(wages, SS_WAGE_BASE[year]) * D("0.062") + wages * D("0.0145"))


def _income_tax(a: Assumptions, ordinary: Decimal, adjustments: Decimal,
                qbi_amt: Decimal) -> Dict[str, Decimal]:
    p = YEARS[a.year]
    agi = whole_dollars(ordinary - adjustments)
    before = max(ZERO, agi - p["std"].value["mfj"])
    q = qbi.deduction(qbi_amt, before, joint=True, year=a.year) if qbi_amt > 0 else ZERO
    ti = max(ZERO, before - q)
    tax = regular_tax(ti, p["brackets"].value["mfj"], p["table_limit"].value)
    tax = max(ZERO, tax - CTC[a.year] * a.children)
    return {"agi": agi, "qbi": q, "taxable": ti, "income_tax": tax}


def run(a: Assumptions) -> Dict[str, Decimal]:
    """Total federal cost to the household for the year under `a`."""
    if not 0 <= a.s_months <= 12:
        raise ValueError("s_months must be 0-12")
    frac_s = D(a.s_months) / D(12)
    if a.s_profit is None or a.s_months in (0, 12):
        s_profit = cents(a.profit * frac_s)
    else:
        if not ZERO <= a.s_profit <= a.profit:
            raise ValueError("s_profit must lie between 0 and the year's profit")
        s_profit = a.s_profit
    sched_c = a.profit - s_profit
    salary = cents(a.salary * frac_s)
    if a.s_months:
        employer = (_half_fica(salary, a.year) + FUTA_NET
                    + cents(min(salary, a.suta_base) * a.suta_rate))
        extra = a.s_corp_extra_cost
    else:
        employer, extra = ZERO, ZERO
    passthrough = s_profit - salary - employer - extra
    se, half = se_tax(sched_c, w2_ss_wages=salary, year=a.year) if sched_c > 0 \
        else (ZERO, ZERO)
    qbi_amt = (sched_c - half) + passthrough
    t = _income_tax(a, sched_c + salary + passthrough + a.spouse_wages, half, qbi_amt)
    fica_both = whole_dollars(2 * _half_fica(salary, a.year)) if salary else ZERO
    unemployment = whole_dollars(employer - _half_fica(salary, a.year)) if salary else ZERO
    total = t["income_tax"] + whole_dollars(se) + fica_both + unemployment + extra
    return {**t, "schedule_c": sched_c, "salary": salary, "passthrough": passthrough,
            "se_tax": whole_dollars(se), "fica": fica_both,
            "unemployment": unemployment, "extra_cost": extra, "total": total}


def compare(a: Assumptions, months=(0, 8, 12)) -> Dict[int, Dict[str, Decimal]]:
    """Run the same assumptions with different months as an S corporation.
    `s_profit` applies only to the month count it was given for."""
    out = {}
    for m in months:
        kw = {**asdict(a), "s_months": m}
        if m != a.s_months:
            kw["s_profit"] = None
        out[m] = run(Assumptions(**kw))
    return out
