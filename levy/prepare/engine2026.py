"""TY2026 Form 1040 for a household (wages, investments, RSUs, crypto, rental).

Changes from the TY2025 household engine (levy.individual.return1040):
- Rev. Proc. 2025-32 brackets, standard deduction, CG thresholds
- SALT cap $40,400, phase-down above MAGI $505,000, floor $10,000
  (Pub. L. 119-21; 2026 Schedule A figures as used in Ch14)
- Form 2441 2026 rate schedule (IRC 21): 50% reduced 1 pt per $2,000 over
  $15,000 to 35%; then 1 pt per $2,000 ($4,000 joint) over $75,000
  ($150,000 joint) to a 20% floor
- CTC $2,200 / ODC $500; ACTC refundable limit $1,700 (Rev. Proc. 2025-32 /
  Pub. L. 119-21 continuity as used in Part III notes)
- Charity cash subject to the 0.5% of AGI floor (IRC 170 as amended)
- Form 5695 (25C/25D) out of scope: credits terminated for property placed
  in service / expenditures after 31 Dec 2025 (IRS FS-2025-05)
Sources opened 16 Nov 2026 (IST). Scope limits raise OutOfScope.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal

from ..core.money import D, ZERO, whole_dollars, cents
from ..core.models import FilingStatus as FS
from ..rules.ty2025 import OutOfScope, ODC_PER_DEPENDENT
from ..rules.packs import us_federal as fed
from ..individual.basis import repair
from ..individual import eitc
from ..individual.facts import Household
from ..individual.return1040 import schedule_e, ScheduleE

NIIT_THRESHOLD = {FS.MFJ: D(250000), FS.QSS: D(250000), FS.MFS: D(125000)}
ADDL_MED_THRESHOLD = {FS.MFJ: D(250000), FS.MFS: D(125000)}
SALT_CAP, SALT_PHASE_START, SALT_FLOOR = D(40400), D(505000), D(10000)
CTC_PER_CHILD = D(2200)
ACTC_PER_CHILD = D(1700)
CHARITY_FLOOR_RATE = D("0.005")
STATUS_KEY = {FS.MFJ: "mfj", FS.SINGLE: "single", FS.HOH: "hoh",
              FS.MFS: "mfs", FS.QSS: "qss"}


def care_rate(agi: Decimal, joint: bool) -> Decimal:
    """IRC 21 applicable percentage for TY2026 (Form 2441 draft line 8 table).

    Bands use 'or fraction thereof' (ROUND_CEILING). Joint second-band step
    is $4,000 over $150,000; other filers $2,000 over $75,000. The 20% floor
    applies once AGI exceeds $206,000 joint / $103,000 other
    (IRS draft Instructions for Form 2441 (2026), What’s New / line 8).
    """
    from decimal import ROUND_CEILING
    if agi <= D(15000):
        return D("0.50")
    # First band: 50% down to 35% in $2,000 steps over $15,000.
    over = agi - D(15000)
    pts = (over / D(2000)).to_integral_value(rounding=ROUND_CEILING)
    pct = max(D(35), D(50) - pts)
    # Second band.
    thresh = D(150000) if joint else D(75000)
    step = D(4000) if joint else D(2000)
    if agi > thresh:
        over2 = agi - thresh
        pts2 = (over2 / step).to_integral_value(rounding=ROUND_CEILING)
        pct = max(D(20), pct - pts2)
    return pct / D(100)


@dataclass
class Return:
    lines: dict = field(default_factory=dict)
    sch8949: list = field(default_factory=list)
    schE: list = field(default_factory=list)
    trace: list = field(default_factory=list)
    year: int = 2026


def compute(h: Household, year: int = 2026) -> Return:
    if year != 2026:
        raise OutOfScope("tax year 2026 only")
    st = h.filing_status
    if st not in (FS.MFJ, FS.SINGLE, FS.HOH):
        raise OutOfScope(f"filing status {st.value}")
    if h.primary_age >= 65 or (h.spouse_age or 0) >= 65:
        raise OutOfScope("65+ deductions not modelled")
    if h.heat_pump_cost:
        raise OutOfScope("25C/25D terminated after 31 Dec 2025 (FS-2025-05)")
    key = STATUS_KEY[st]
    p = fed.YEARS[2026]
    brackets = p["brackets"].value[key]
    std = p["std"].value[key]
    cg = p["cg"].value[key]
    limit = p["table_limit"].value
    R = Return(year=year)
    L = R.lines
    L["1a wages"] = whole_dollars(sum((w.wages for w in h.w2s), ZERO))
    L["2b taxable interest"] = whole_dollars(h.interest)
    L["3a qualified dividends"] = whole_dollars(h.qualified_dividends)
    L["3b ordinary dividends"] = whole_dollars(h.ordinary_dividends)
    if h.qualified_529_distribution > h.qualified_529_expenses:
        raise OutOfScope("non-qualified 529 distribution not modelled")
    R.sch8949 = repair(h.sales, h.vests, h.basis_records)
    st_net = whole_dollars(sum((x.gain for x in R.sch8949 if not x.long_term), ZERO))
    lt_net = whole_dollars(sum((x.gain for x in R.sch8949 if x.long_term), ZERO))
    net_cg = st_net + lt_net
    L["7 capital gain or (loss)"] = max(net_cg, D(-3000))
    pre_e = (L["1a wages"] + L["2b taxable interest"] + L["3b ordinary dividends"]
             + L["7 capital gain or (loss)"])
    sched_e = ZERO
    for r in h.rentals:
        e = schedule_e(r, year, pre_e)
        R.schE.append(e)
        sched_e += e.allowed
    L["Sch 1 line 5 rental"] = sched_e
    L["9 total income"] = pre_e + sched_e
    L["11 AGI"] = L["9 total income"]
    agi = L["11 AGI"]
    it = h.itemized
    salt_cap = max(SALT_FLOOR, SALT_CAP - max(ZERO, agi - SALT_PHASE_START) * D("0.3"))
    salt = min(whole_dollars(it.real_estate_tax + it.state_local_income_tax), salt_cap)
    floor = whole_dollars(agi * CHARITY_FLOOR_RATE)
    charity = max(ZERO, whole_dollars(it.charity_cash) - floor)
    sched_a = salt + whole_dollars(it.mortgage_interest) + charity
    L["Sch A total"] = sched_a
    L["12 deduction"] = max(std, sched_a)
    R.trace.append({"deduction": "itemized" if sched_a > std else "standard",
                    "schedule_a": str(sched_a), "salt_cap": str(salt_cap),
                    "charity_floor": str(floor), "standard": str(std)})
    L["15 taxable income"] = max(ZERO, agi - L["12 deduction"])
    ti = L["15 taxable income"]
    qualified = L["3a qualified dividends"] + max(ZERO, min(lt_net, net_cg))
    if qualified > 0:
        L["16 tax"] = fed.qdcg_tax(ti, L["3a qualified dividends"],
                                   max(ZERO, min(lt_net, net_cg)),
                                   brackets, cg, limit)
    else:
        L["16 tax"] = fed.regular_tax(ti, brackets, limit)
    tax = L["16 tax"]
    care = ZERO
    if h.care_qualifying_persons:
        limit_exp = D(3000) if h.care_qualifying_persons == 1 else D(6000)
        rate = care_rate(agi, joint=(st == FS.MFJ))
        care = whole_dollars(min(h.care_expenses, limit_exp) * rate)
        R.trace.append({"2441": {"rate": str(rate), "expenses": str(h.care_expenses),
                                 "limit": str(limit_exp), "credit": str(care)}})
    kids = [d for d in h.dependents if d.is_ctc_qualifying_child()]
    others = [d for d in h.dependents if not d.is_ctc_qualifying_child()]
    if len(kids) >= 3:
        raise OutOfScope("three or more QC: ACTC alternative method")
    start = {FS.MFJ: D(400000), FS.QSS: D(400000)}.get(st, D(200000))
    red = ((max(ZERO, agi - start) / 1000).to_integral_value(rounding="ROUND_CEILING")) * 50
    ctc = max(ZERO, CTC_PER_CHILD * len(kids) + ODC_PER_DEPENDENT * len(others) - red)
    remaining = tax
    L["Sch 3 line 2 dependent care"] = min(care, remaining)
    remaining -= L["Sch 3 line 2 dependent care"]
    L["19 CTC/ODC"] = min(ctc, remaining)
    remaining -= L["19 CTC/ODC"]
    L["Sch 3 line 5b energy"] = ZERO   # 25C/25D terminated
    earned = sum((w.wages for w in h.w2s), ZERO)
    unused = ctc - L["19 CTC/ODC"]
    unused_kids = min(unused, max(ZERO, CTC_PER_CHILD * len(kids) - red))
    actc = min(unused_kids, ACTC_PER_CHILD * len(kids),
               whole_dollars(max(ZERO, earned - D(2500)) * D("0.15")))
    L["22 tax after credits"] = remaining
    med_wages = sum((w.medicare_wages for w in h.w2s), ZERO)
    addl = whole_dollars(max(ZERO, med_wages - ADDL_MED_THRESHOLD.get(st, D(200000))) * D("0.009"))
    L["Sch 2 line 11 additional Medicare (8959)"] = addl
    nii = (L["2b taxable interest"] + L["3b ordinary dividends"]
           + max(ZERO, L["7 capital gain or (loss)"]) + max(ZERO, sched_e))
    niit = whole_dollars(min(nii, max(ZERO, agi - NIIT_THRESHOLD.get(st, D(200000)))) * D("0.038"))
    L["Sch 2 line 12 NIIT (8960)"] = niit
    R.trace.append({"8960": {"nii": str(nii),
                             "magi_over": str(max(ZERO, agi - NIIT_THRESHOLD.get(st, D(200000))))}})
    L["24 total tax"] = remaining + addl + niit
    fed_w = whole_dollars(sum((w.fed_withholding for w in h.w2s), ZERO))
    addl_withheld = whole_dollars(sum(
        (max(ZERO, w.medicare_withheld - cents(w.medicare_wages * D("0.0145")))
         for w in h.w2s), ZERO))
    L["25a W-2 withholding"] = fed_w
    L["25c other withholding (8959)"] = addl_withheld
    inv = (L["2b taxable interest"] + L["3b ordinary dividends"]
           + max(ZERO, L["7 capital gain or (loss)"]) + max(ZERO, sched_e))
    claim = eitc.Claim("mfj" if st == FS.MFJ else ("hoh" if st == FS.HOH else "single"),
                       whole_dollars(earned), agi, inv, h.primary_age, h.spouse_age,
                       children=tuple(eitc.Child(d.first_name, d.age_at_year_end,
                                                 months_with_taxpayer=d.months_lived_with_taxpayer,
                                                 valid_ssn=d.has_valid_ssn)
                                      for d in h.dependents))
    L["27 earned income credit"], why = eitc.amount(claim)
    R.trace.append({"EIC": why})
    L["28 additional child tax credit"] = actc
    L["33 total payments"] = (fed_w + addl_withheld + L["27 earned income credit"]
                              + L["28 additional child tax credit"])
    diff = L["33 total payments"] - L["24 total tax"]
    L["34 overpaid"] = max(ZERO, diff)
    L["37 amount you owe"] = max(ZERO, -diff)
    return R
