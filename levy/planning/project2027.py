"""A TY2027 projection for a married-filing-jointly household.

Parameters from Rev. Proc. 2026-35 (5 Nov 2026): MFJ brackets, the
standard deduction, the 0% and 15% capital-gain breakpoints and the child
tax credit. Thresholds the statute doesn't index (NIIT, Additional
Medicare, the CTC phase-out start) are fixed in the Code. This is a
projection tool for planning; it computes what it is given and nothing
else (no AMT, no phase-outs above the household's range).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List

from ..core.money import D, ZERO

SOURCE = "Rev. Proc. 2026-35, sections 3.01, 3.03, 3.05, 3.15"
MFJ_2027 = [(D(25600), D("0.10")), (D(104050), D("0.12")),
            (D(218250), D("0.22")), (D(416650), D("0.24")),
            (D(529100), D("0.32")), (D(793650), D("0.35")),
            (None, D("0.37"))]
STD_MFJ_2027 = D(33200)
QD_ZERO_MFJ_2027 = D(102100)
QD_15_MFJ_2027 = D(633600)
CTC_2027 = D(2300)
ODC = D(500)
CTC_PHASE_START_MFJ = D(400000)
CHARITY_FLOOR = D("0.005")
NIIT_T = D(250000)
ADDL_MED_T = D(250000)


def _r(x: Decimal) -> Decimal:
    return x.quantize(D(1), ROUND_HALF_UP)


def ordinary_tax(ti: Decimal, brackets=MFJ_2027) -> Decimal:
    tax, lo = ZERO, ZERO
    for hi, rate in brackets:
        top = ti if hi is None else min(ti, hi)
        if top > lo:
            tax += (top - lo) * rate
        if hi is None or ti <= hi:
            break
        lo = hi
    return tax


def tax_with_qdcg(ti: Decimal, pref: Decimal) -> Decimal:
    """Qualified Dividends and Capital Gain Tax Worksheet, simplified."""
    pref = max(ZERO, min(pref, ti))
    ordinary = ti - pref
    zero_room = max(ZERO, QD_ZERO_MFJ_2027 - ordinary)
    at0 = min(pref, zero_room)
    fifteen_room = max(ZERO, QD_15_MFJ_2027 - max(ordinary, QD_ZERO_MFJ_2027))
    at15 = min(pref - at0, fifteen_room)
    at20 = pref - at0 - at15
    t = ordinary_tax(ordinary) + at15 * D("0.15") + at20 * D("0.20")
    return min(t, ordinary_tax(ti))


@dataclass
class Inputs:
    wages: Decimal
    medicare_wages: Decimal
    interest: Decimal
    ordinary_dividends: Decimal
    qualified_dividends: Decimal
    st_gain: Decimal
    lt_gain: Decimal
    rental: Decimal
    mortgage_interest: Decimal
    salt: Decimal
    charity: Decimal
    ctc_children: int
    other_dependents: int
    care_credit: Decimal
    nii_extra: Decimal = ZERO       # NII items not above (e.g. rental net)
    notes: List[str] = field(default_factory=list)


def project(i: Inputs) -> Dict[str, Decimal]:
    agi = (i.wages + i.interest + i.ordinary_dividends + i.st_gain
           + i.lt_gain + i.rental)
    charity = max(ZERO, i.charity - agi * CHARITY_FLOOR)
    sch_a = _r(i.mortgage_interest + min(i.salt, D(40804)) + charity)
    ded = max(sch_a, STD_MFJ_2027)
    ti = max(ZERO, agi - ded)
    pref = i.qualified_dividends + max(ZERO, i.lt_gain)
    tax = _r(tax_with_qdcg(ti, pref))
    ctc = CTC_2027 * i.ctc_children + ODC * i.other_dependents
    over = max(ZERO, agi - CTC_PHASE_START_MFJ)
    steps = (over / 1000).to_integral_value(rounding="ROUND_CEILING")
    ctc = max(ZERO, ctc - steps * 50)
    after = max(ZERO, tax - ctc - i.care_credit)
    addl = _r(max(ZERO, i.medicare_wages - ADDL_MED_T) * D("0.009"))
    nii = (i.interest + i.ordinary_dividends + i.st_gain + i.lt_gain
           + i.nii_extra)
    niit = _r(max(ZERO, min(nii, agi - NIIT_T)) * D("0.038"))
    return {"agi": _r(agi), "schedule_a": sch_a, "deduction": ded,
            "itemize": D(1) if sch_a > STD_MFJ_2027 else ZERO,
            "taxable_income": _r(ti), "tax": tax, "ctc_odc": ctc,
            "care": i.care_credit, "tax_after_credits": _r(after),
            "addl_medicare": addl, "niit": niit,
            "total_tax": _r(after) + addl + niit}
