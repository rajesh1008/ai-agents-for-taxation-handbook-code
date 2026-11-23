"""Entity choice for one owner: sole proprietorship vs S corporation vs C corporation.

Federal only, one year, TY2025 law, one business profit before owner pay. Every assumption is
an argument with a default, printed with the result. It ranks totals; it does not decide.
- Sole proprietor: SE tax on Schedule C profit; half SE tax deductible; QBI on profit less
  half SE tax.
- S corporation: owner salary with both halves of FICA, FUTA and state unemployment as
  business costs; profit after salary and employer taxes passes through (no SE tax); QBI on
  that profit; extra compliance cost (payroll, 1120-S).
- C corporation: same salary; corporate tax 21% on the rest; after-tax profit distributed as
  qualified dividends (optional), with NIIT if over threshold; extra compliance cost.
Household: married filing jointly, standard deduction, other W-2 wages of the spouse, one CTC
child. Excludes state tax, retirement plans, Additional Medicare tax.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Dict

from ..core.money import D, ZERO, cents, whole_dollars
from ..core.models import FilingStatus as FS
from ..rules.ty2025 import qdcg_tax, regular_tax, STANDARD_DEDUCTION, CTC_PER_CHILD
from . import qbi
from .selfemp import se_tax, SS_WAGE_BASE

YEAR = 2025


@dataclass
class Assumptions:
    spouse_wages: Decimal = D(0)
    ctc_children: int = 0
    salary: Decimal = D(60000)
    suta_rate: Decimal = D("0.025")
    suta_base: Decimal = D(9500)
    s_corp_extra_cost: Decimal = D(2400)        # payroll service + 1120-S preparation
    c_corp_extra_cost: Decimal = D(3000)        # payroll service + 1120 preparation
    distribute_c_profit: bool = True


def _fica(wages: Decimal) -> Decimal:
    """One half (employee or employer) of FICA on wages."""
    return cents(min(wages, SS_WAGE_BASE[YEAR]) * D("0.062") + wages * D("0.0145"))


def _income_tax(ordinary: Decimal, qualified: Decimal, qbi_amt: Decimal, a: Assumptions,
                adjustments: Decimal = ZERO) -> Dict[str, Decimal]:
    agi = whole_dollars(ordinary + qualified - adjustments)
    before_qbi = max(ZERO, agi - STANDARD_DEDUCTION[FS.MFJ])
    q = qbi.deduction(qbi_amt, before_qbi, qualified, joint=True, year=YEAR) if qbi_amt > 0 else ZERO
    ti = max(ZERO, before_qbi - q)
    tax = qdcg_tax(ti, min(qualified, ti), FS.MFJ) if qualified > 0 else regular_tax(ti, FS.MFJ)
    tax = max(ZERO, tax - CTC_PER_CHILD * a.ctc_children)
    niit = whole_dollars(min(qualified, max(ZERO, agi - D(250000))) * D("0.038"))
    return {"agi": agi, "qbi": q, "taxable": ti, "income_tax": tax, "niit": niit}


def sole_prop(profit: Decimal, a: Assumptions) -> Dict[str, Decimal]:
    se, half = se_tax(profit, year=YEAR)
    t = _income_tax(profit + a.spouse_wages, ZERO, profit - half, a, adjustments=half)
    total = t["income_tax"] + t["niit"] + whole_dollars(se)
    return {**t, "se_or_fica": whole_dollars(se), "corp_tax": ZERO, "extra_cost": ZERO,
            "total": total}


def s_corp(profit: Decimal, a: Assumptions) -> Dict[str, Decimal]:
    s = a.salary
    employer = _fica(s) + D(42) + cents(min(s, a.suta_base) * a.suta_rate)
    passthrough = profit - s - employer - a.s_corp_extra_cost
    t = _income_tax(s + passthrough + a.spouse_wages, ZERO, passthrough, a)
    fica_both = whole_dollars(2 * _fica(s))
    unemployment = whole_dollars(employer - _fica(s))
    total = t["income_tax"] + t["niit"] + fica_both + unemployment + a.s_corp_extra_cost
    return {**t, "se_or_fica": fica_both + unemployment, "corp_tax": ZERO,
            "extra_cost": a.s_corp_extra_cost, "total": total}


def c_corp(profit: Decimal, a: Assumptions) -> Dict[str, Decimal]:
    s = a.salary
    employer = _fica(s) + D(42) + cents(min(s, a.suta_base) * a.suta_rate)
    corp_income = max(ZERO, profit - s - employer - a.c_corp_extra_cost)
    corp_tax = whole_dollars(corp_income * D("0.21"))
    dividend = corp_income - corp_tax if a.distribute_c_profit else ZERO
    t = _income_tax(s + a.spouse_wages, dividend, ZERO, a)
    fica_both = whole_dollars(2 * _fica(s))
    unemployment = whole_dollars(employer - _fica(s))
    total = (t["income_tax"] + t["niit"] + fica_both + unemployment + corp_tax
             + a.c_corp_extra_cost)
    return {**t, "se_or_fica": fica_both + unemployment, "corp_tax": corp_tax,
            "extra_cost": a.c_corp_extra_cost, "total": total}


def compare(profit: Decimal, a: Assumptions) -> Dict[str, Dict[str, Decimal]]:
    return {"sole proprietor": sole_prop(profit, a), "S corporation": s_corp(profit, a),
            "C corporation": c_corp(profit, a)}
