"""TY2025 return for a retired household: Social Security, IRA or pension, interest.

Implements what Levy's main engine leaves out of scope for filers 65 and older:
- Pub 915 (2025) Worksheet 1, taxable Social Security benefits, lines 1 to 19
- the standard deduction chart for people born before 2 January 1961 (no blindness boxes)
- Schedule 1-A Part V, enhanced deduction for seniors: $6,000 per person, less 6% of
  MAGI over $75,000 ($150,000 joint)
Single and married filing jointly only; anything else raises OutOfScope.
Sources: chapters/ch32_household_agents/sources/us_pub915_2025_extract.txt and
us_1040_2025_senior_extract.txt.
"""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.money import D, ZERO, whole_dollars
from ..core.models import FilingStatus as FS
from ..rules.ty2025 import regular_tax, OutOfScope

SS_BASE = {FS.SINGLE: D(25000), FS.MFJ: D(32000)}
SS_SECOND = {FS.SINGLE: D(9000), FS.MFJ: D(12000)}
# Standard deduction chart, people born before 2 January 1961: boxes checked -> amount
STD_65 = {FS.SINGLE: {1: D(17750)}, FS.MFJ: {1: D(33100), 2: D(34700)}}
SENIOR_MAX, SENIOR_RATE = D(6000), D("0.06")
SENIOR_THRESHOLD = {FS.SINGLE: D(75000), FS.MFJ: D(150000)}


def ss_worksheet(benefits, other_income, status, tax_exempt_interest=ZERO,
                 adjustments=ZERO) -> dict:
    """Pub 915 Worksheet 1. other_income is line 3 (1040 lines 1z, 2b, 3b, 4b, 5b, 7, 8);
    adjustments is line 7 (Schedule 1 lines 11-20, 23, 25). Returns every line."""
    if status not in SS_BASE:
        raise OutOfScope(f"Worksheet 1 for {status.value}")
    w = {1: D(benefits)}
    w[2] = w[1] * D("0.5")
    w[3], w[4], w[5] = D(other_income), D(tax_exempt_interest), ZERO
    w[6] = w[2] + w[3] + w[4] + w[5]
    w[7] = D(adjustments)
    if w[7] >= w[6]:
        return {**w, 19: ZERO, "stop": 8}
    w[8] = w[6] - w[7]
    w[9] = SS_BASE[status]
    if w[9] >= w[8]:
        return {**w, 19: ZERO, "stop": 10}
    w[10] = w[8] - w[9]
    w[11] = SS_SECOND[status]
    w[12] = max(ZERO, w[10] - w[11])
    w[13] = min(w[10], w[11])
    w[14] = w[13] * D("0.5")
    w[15] = min(w[2], w[14])
    w[16] = w[12] * D("0.85")
    w[17] = w[15] + w[16]
    w[18] = w[1] * D("0.85")
    w[19] = min(w[17], w[18])
    return {k: (whole_dollars(v) if not isinstance(k, str) else v) for k, v in w.items()}


def senior_deduction(magi, status, qualifying: int) -> dict:
    """Schedule 1-A Part V, lines 31 to 37."""
    s = {31: D(magi), 32: SENIOR_THRESHOLD[status]}
    s[33] = max(ZERO, s[31] - s[32])
    s[34] = whole_dollars(s[33] * SENIOR_RATE)
    s[35] = max(ZERO, SENIOR_MAX - s[34])
    s[37] = s[35] * qualifying
    return s


@dataclass
class SeniorFacts:
    id: str
    status: FS
    age: int
    spouse_age: int | None = None
    ssa_box5: D = ZERO            # SSA-1099 net benefits
    ssa_withheld: D = ZERO        # SSA-1099 box 6
    ira_gross: D = ZERO           # 1099-R box 1
    ira_taxable: D = ZERO         # 1099-R box 2a
    ira_withheld: D = ZERO        # 1099-R box 4
    pension_taxable: D = ZERO
    interest: D = ZERO
    tax_exempt_interest: D = ZERO
    wages: D = ZERO


@dataclass
class SeniorReturn:
    lines: dict = field(default_factory=dict)
    worksheet: dict = field(default_factory=dict)
    schedule_1a: dict = field(default_factory=dict)
    trace: list = field(default_factory=list)


def compute(f: SeniorFacts) -> SeniorReturn:
    if f.status not in (FS.SINGLE, FS.MFJ):
        raise OutOfScope(f"filing status {f.status.value}")
    n65 = (f.age >= 65) + (f.status == FS.MFJ and (f.spouse_age or 0) >= 65)
    if n65 == 0:
        raise OutOfScope("no one 65 or older: use levy.individual.return1040")
    R = SeniorReturn()
    L = R.lines
    L["1a wages"] = whole_dollars(f.wages)
    L["2a tax-exempt interest"] = whole_dollars(f.tax_exempt_interest)
    L["2b taxable interest"] = whole_dollars(f.interest)
    L["4a IRA distributions"] = whole_dollars(f.ira_gross)
    L["4b taxable amount"] = whole_dollars(f.ira_taxable)
    L["5b pensions taxable"] = whole_dollars(f.pension_taxable)
    L["6a social security benefits"] = whole_dollars(f.ssa_box5)
    other = L["1a wages"] + L["2b taxable interest"] + L["4b taxable amount"] + L["5b pensions taxable"]
    R.worksheet = ss_worksheet(L["6a social security benefits"], other, f.status,
                               L["2a tax-exempt interest"])
    L["6b taxable amount"] = R.worksheet[19]
    R.trace.append({"Pub 915 Worksheet 1": {k: str(v) for k, v in R.worksheet.items()}})
    L["9 total income"] = other + L["6b taxable amount"]
    L["11 AGI"] = L["9 total income"]
    boxes = n65
    L["12e standard deduction"] = STD_65[f.status][boxes]
    R.trace.append({"standard deduction": f"chart for people born before 2 January 1961, "
                    f"{boxes} box(es) checked"})
    qualifying = n65 if f.status == FS.MFJ else 1
    R.schedule_1a = senior_deduction(L["11 AGI"], f.status, qualifying)
    L["13b Schedule 1-A"] = R.schedule_1a[37]
    R.trace.append({"Schedule 1-A Part V": {k: str(v) for k, v in R.schedule_1a.items()}})
    L["14 total deductions"] = L["12e standard deduction"] + L["13b Schedule 1-A"]
    L["15 taxable income"] = max(ZERO, L["11 AGI"] - L["14 total deductions"])
    L["16 tax"] = regular_tax(L["15 taxable income"], f.status)
    L["24 total tax"] = L["16 tax"]
    L["25b 1099 withholding"] = whole_dollars(f.ira_withheld + f.ssa_withheld)
    L["33 total payments"] = L["25b 1099 withholding"]
    diff = L["33 total payments"] - L["24 total tax"]
    L["34 overpaid"] = max(ZERO, diff)
    L["37 amount you owe"] = max(ZERO, -diff)
    return R
