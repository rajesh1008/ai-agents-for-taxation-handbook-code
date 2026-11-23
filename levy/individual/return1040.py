"""TY2025 Form 1040 for a household with wages, investments, RSUs, crypto and a rental.

Builds on levy.rules.ty2025 (brackets, Tax Table, QDCG worksheet, CTC constants) and adds:
- Form 8949 / Schedule D (via basis.repair), capital loss limit $3,000 ($1,500 MFS)
- Schedule E with residential rental MACRS (27.5 years, straight line, mid-month) and
  Form 8582 (passive losses: $25,000 special allowance phased out from $100,000 to
  $150,000 of MAGI; suspended losses carried forward)
- Schedule A vs standard deduction; 2025 SALT cap $40,000, reduced by 30% of MAGI over
  $500,000, not below $10,000 (2025 Schedule A instructions)
- Form 2441 (2025: 20% for AGI over $43,000; $3,000 / $6,000 expense limits)
- Schedule 8812 ACTC ($1,700 per child, 15% of earned income over $2,500) and
  the EIC (levy.individual.eitc)
- Form 5695 heat pump: 30%, $2,000 annual limit, QMID required for 2025 property
- Form 8959 Additional Medicare Tax (0.9% over $250,000 MFJ / $200,000 single / $125,000 MFS)
- Form 8960 NIIT (3.8% of the lesser of NII and MAGI over $250,000 MFJ / $200,000 / $125,000)
Sources opened 15 Nov 2026 (IST). Scope limits raise OutOfScope.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from ..core.money import D, ZERO, whole_dollars, cents
from ..core.models import FilingStatus as FS
from ..rules.ty2025 import (regular_tax, qdcg_tax, STANDARD_DEDUCTION, CTC_PER_CHILD,
                            ODC_PER_DEPENDENT, CTC_PHASEOUT_START, CTC_PHASEOUT_DEFAULT,
                            OutOfScope, SALT_2025)
from .basis import repair
from . import eitc
from .facts import Household, Rental

NIIT_THRESHOLD = {FS.MFJ: D(250000), FS.QSS: D(250000), FS.MFS: D(125000)}
ADDL_MED_THRESHOLD = {FS.MFJ: D(250000), FS.MFS: D(125000)}
SALT_CAP, SALT_PHASE_START, SALT_FLOOR = SALT_2025   # keyed in ty2025
ACTC_PER_CHILD = D(1700)     # 2025 refundable limit per qualifying child


def macrs_residential(basis: Decimal, placed: date, year: int) -> Decimal:
    """27.5-year straight line, mid-month convention (Pub 946 Table A-6 logic)."""
    annual = basis / D("27.5")
    if year < placed.year:
        return ZERO
    if year == placed.year:
        months = D(12 - placed.month) + D("0.5")
        return whole_dollars(annual * months / 12)
    # years after placement: full year until fully depreciated (enough for this book's horizon)
    end_year = placed.year + 28
    if year > end_year:
        return ZERO
    return whole_dollars(annual)


@dataclass
class ScheduleE:
    address: str
    rents: Decimal
    expenses: Decimal
    depreciation: Decimal
    net: Decimal
    allowed: Decimal              # after Form 8582
    carryforward: Decimal


def schedule_e(r: Rental, year: int, magi: Decimal, other_passive_income=ZERO) -> ScheduleE:
    dep = macrs_residential(r.building_basis, r.placed_in_service, year)
    for cost, placed in getattr(r, "improvements", []):
        dep += macrs_residential(D(cost), placed, year)
    exp = sum((D(v) for v in r.expenses.values()), ZERO)
    net = whole_dollars(r.rents) - whole_dollars(exp) - dep
    total = net - r.prior_suspended_loss            # combine with prior-year suspended loss
    if total >= 0:
        return ScheduleE(r.address, r.rents, exp, dep, net, total, ZERO)
    # loss: allowed up to passive income plus the special allowance for active participation
    allowance = ZERO
    if r.active_participation:
        allowance = max(ZERO, D(25000) - max(ZERO, magi - D(100000)) / 2)
        allowance = min(D(25000), allowance)
    allowed_loss = min(-total, allowance)
    return ScheduleE(r.address, r.rents, exp, dep, net, -allowed_loss, -total - allowed_loss)


@dataclass
class Return:
    lines: dict = field(default_factory=dict)
    sch8949: list = field(default_factory=list)
    schE: list = field(default_factory=list)
    trace: list = field(default_factory=list)


def compute(h: Household, year: int = 2025) -> Return:
    if year != 2025:
        raise OutOfScope("tax year 2025 only")
    st = h.filing_status
    if st not in (FS.MFJ, FS.SINGLE, FS.HOH):
        raise OutOfScope(f"filing status {st.value}")
    if h.primary_age >= 65 or (h.spouse_age or 0) >= 65:
        raise OutOfScope("65+ deductions not modelled")
    R = Return()
    L = R.lines
    # ---- income
    L["1a wages"] = whole_dollars(sum((w.wages for w in h.w2s), ZERO))
    L["2b taxable interest"] = whole_dollars(h.interest)
    L["3a qualified dividends"] = whole_dollars(h.qualified_dividends)
    L["3b ordinary dividends"] = whole_dollars(h.ordinary_dividends)
    if h.qualified_529_distribution > h.qualified_529_expenses:
        raise OutOfScope("non-qualified 529 distribution (earnings ratio) not modelled")
    R.sch8949 = repair(h.sales, h.vests, h.basis_records)
    st_net = whole_dollars(sum((x.gain for x in R.sch8949 if not x.long_term), ZERO))
    lt_net = whole_dollars(sum((x.gain for x in R.sch8949 if x.long_term), ZERO))
    net_cg = st_net + lt_net
    L["7 capital gain or (loss)"] = max(net_cg, D(-3000))
    # MAGI for the passive allowance: AGI without passive losses (simplified: before Sch E)
    pre_e = L["1a wages"] + L["2b taxable interest"] + L["3b ordinary dividends"] + L["7 capital gain or (loss)"]
    if h.other_income:
        L["Sch 1 line 8z other income"] = whole_dollars(h.other_income)
        pre_e += L["Sch 1 line 8z other income"]
    sched_e = ZERO
    for r in h.rentals:
        e = schedule_e(r, year, pre_e)
        R.schE.append(e)
        sched_e += e.allowed
    L["Sch 1 line 5 rental"] = sched_e
    L["9 total income"] = pre_e + sched_e
    L["11 AGI"] = L["9 total income"]                  # no adjustments in scope
    agi = L["11 AGI"]
    # ---- deductions
    it = h.itemized
    salt_cap = max(SALT_FLOOR, SALT_CAP - max(ZERO, agi - SALT_PHASE_START) * D("0.3"))
    salt = min(whole_dollars(it.real_estate_tax + it.state_local_income_tax), salt_cap)
    sched_a = salt + whole_dollars(it.mortgage_interest) + whole_dollars(it.charity_cash)
    std = STANDARD_DEDUCTION[st]
    L["Sch A total"] = sched_a
    L["12 deduction"] = max(std, sched_a)
    R.trace.append({"deduction": "itemized" if sched_a > std else "standard",
                    "schedule_a": str(sched_a), "salt_cap": str(salt_cap), "standard": str(std)})
    L["15 taxable income"] = max(ZERO, agi - L["12 deduction"])
    ti = L["15 taxable income"]
    # ---- tax: QDCG worksheet with qualified dividends + net LTCG (if both gains)
    qualified = L["3a qualified dividends"] + max(ZERO, min(lt_net, net_cg))
    L["16 tax"] = qdcg_tax(ti, qualified, st, R.trace) if qualified > 0 else regular_tax(ti, st)
    tax = L["16 tax"]
    # ---- nonrefundable credits, in form order
    care = ZERO
    if h.care_qualifying_persons:
        limit = D(3000) if h.care_qualifying_persons == 1 else D(6000)
        rate = D("0.20") if agi > D(43000) else None
        if rate is None:
            raise OutOfScope("2441 sliding rate below $43,000 AGI not modelled")
        care = whole_dollars(min(h.care_expenses, limit) * rate)
    kids = [d for d in h.dependents if d.is_ctc_qualifying_child()]
    others = [d for d in h.dependents if not d.is_ctc_qualifying_child()]
    if len(kids) >= 3:
        raise OutOfScope("three or more qualifying children: ACTC alternative method")
    start = CTC_PHASEOUT_START.get(st, CTC_PHASEOUT_DEFAULT)
    red = ((max(ZERO, agi - start) / 1000).to_integral_value(rounding="ROUND_CEILING")) * 50
    ctc = max(ZERO, CTC_PER_CHILD * len(kids) + ODC_PER_DEPENDENT * len(others) - red)
    energy = ZERO
    if h.heat_pump_cost:
        if not h.heat_pump_qmid:
            R.trace.append({"5695": "heat pump has no QMID: credit not allowed for 2025 property"})
        else:
            energy = min(D(2000), whole_dollars(h.heat_pump_cost * D("0.30")))
    remaining = tax
    L["Sch 3 line 2 dependent care"] = min(care, remaining); remaining -= L["Sch 3 line 2 dependent care"]
    L["19 CTC/ODC"] = min(ctc, remaining); remaining -= L["19 CTC/ODC"]
    L["Sch 3 line 5b energy"] = min(energy, remaining); remaining -= L["Sch 3 line 5b energy"]
    # Schedule 8812 Part II-A: refundable ACTC, $1,700 per qualifying child for 2025,
    # limited to 15% of earned income over $2,500 (fewer than three children)
    earned = sum((w.wages for w in h.w2s), ZERO)
    unused = ctc - L["19 CTC/ODC"]
    unused_kids = min(unused, max(ZERO, CTC_PER_CHILD * len(kids) - red))
    actc = min(unused_kids, ACTC_PER_CHILD * len(kids),
               whole_dollars(max(ZERO, earned - D(2500)) * D("0.15")))
    L["22 tax after credits"] = remaining
    # ---- other taxes
    med_wages = sum((w.medicare_wages for w in h.w2s), ZERO)
    addl = whole_dollars(max(ZERO, med_wages - ADDL_MED_THRESHOLD.get(st, D(200000))) * D("0.009"))
    L["Sch 2 line 11 additional Medicare (8959)"] = addl
    nii = L["2b taxable interest"] + L["3b ordinary dividends"] + max(ZERO, L["7 capital gain or (loss)"]) \
        + max(ZERO, sched_e)
    niit = whole_dollars(min(nii, max(ZERO, agi - NIIT_THRESHOLD.get(st, D(200000)))) * D("0.038"))
    L["Sch 2 line 12 NIIT (8960)"] = niit
    R.trace.append({"8960": {"nii": str(nii), "magi_over": str(max(ZERO, agi - NIIT_THRESHOLD.get(st, D(200000))))}})
    L["24 total tax"] = remaining + addl + niit
    # ---- payments
    fed = whole_dollars(sum((w.fed_withholding for w in h.w2s), ZERO))
    # Additional Medicare withheld by employers (box 6 above 1.45% of box 5) is a payment (8959 line 24)
    addl_withheld = whole_dollars(sum((max(ZERO, w.medicare_withheld - cents(w.medicare_wages * D("0.0145")))
                                       for w in h.w2s), ZERO))
    L["25a W-2 withholding"] = fed
    L["25c other withholding (8959)"] = addl_withheld
    inv = L["2b taxable interest"] + L["3b ordinary dividends"] \
        + max(ZERO, L["7 capital gain or (loss)"]) + max(ZERO, sched_e)
    claim = eitc.Claim("mfj" if st == FS.MFJ else ("hoh" if st == FS.HOH else "single"),
                       whole_dollars(earned), agi, inv, h.primary_age, h.spouse_age,
                       children=tuple(eitc.Child(d.first_name, d.age_at_year_end,
                                                 months_with_taxpayer=d.months_lived_with_taxpayer,
                                                 valid_ssn=d.has_valid_ssn)
                                      for d in h.dependents))
    L["27 earned income credit"], why = eitc.amount(claim)
    R.trace.append({"EIC": why})
    L["28 additional child tax credit"] = actc
    L["33 total payments"] = (fed + addl_withheld + L["27 earned income credit"]
                              + L["28 additional child tax credit"])
    diff = L["33 total payments"] - L["24 total tax"]
    L["34 overpaid"] = max(ZERO, diff)
    L["37 amount you owe"] = max(ZERO, -diff)
    return R
