"""Deterministic TY2025 federal individual engine for the Part I scope.

Every constant cites its source. Sources were opened on 15 Nov 2026 (IST):
- Rev. Proc. 2024-40 s.2.01 (rate tables), s.2.03 (capital gain rate thresholds), s.2.05 (ACTC $1,700)
- IRS 'Credits and deductions for individuals' and Pub. 17 (2025): standard deduction as amended
  by Public Law 119-21 (the 2025 reconciliation act): $15,750 / $31,500 / $23,625
- IRS 'Child Tax Credit' page: $2,200 per child, phase-out above $200,000 / $400,000
- Form 1040 instructions: taxable income under $100,000 must use the Tax Table

Scope (Part I): wages, taxable interest, ordinary and qualified dividends, standard deduction,
CTC/ODC/ACTC for at most two qualifying children. Anything else raises OutOfScope rather than
guessing. That refusal is a design decision, explained in Chapter 4.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Tuple
from ..core.money import D, ZERO, whole_dollars
from ..core.models import TaxpayerCase, FilingStatus as FS


class OutOfScope(Exception):
    """Raised when a case needs a rule this engine does not implement."""


INF = Decimal("1e15")

# (upper bound, rate) per filing status. Rev. Proc. 2024-40, s.2.01, Tables 1-4.
BRACKETS: Dict[FS, List[Tuple[Decimal, Decimal]]] = {
    FS.MFJ: [(D(23850), D("0.10")), (D(96950), D("0.12")), (D(206700), D("0.22")), (D(394600), D("0.24")),
             (D(501050), D("0.32")), (D(751600), D("0.35")), (INF, D("0.37"))],
    FS.HOH: [(D(17000), D("0.10")), (D(64850), D("0.12")), (D(103350), D("0.22")), (D(197300), D("0.24")),
             (D(250500), D("0.32")), (D(626350), D("0.35")), (INF, D("0.37"))],
    FS.SINGLE: [(D(11925), D("0.10")), (D(48475), D("0.12")), (D(103350), D("0.22")), (D(197300), D("0.24")),
                (D(250525), D("0.32")), (D(626350), D("0.35")), (INF, D("0.37"))],
    FS.MFS: [(D(11925), D("0.10")), (D(48475), D("0.12")), (D(103350), D("0.22")), (D(197300), D("0.24")),
             (D(250525), D("0.32")), (D(375800), D("0.35")), (INF, D("0.37"))],
}
BRACKETS[FS.QSS] = BRACKETS[FS.MFJ]

STANDARD_DEDUCTION = {FS.SINGLE: D(15750), FS.MFS: D(15750), FS.MFJ: D(31500), FS.QSS: D(31500), FS.HOH: D(23625)}

# Rev. Proc. 2024-40 s.2.03: maximum zero-rate amount, maximum 15% rate amount.
CG_THRESHOLDS = {FS.MFJ: (D(96700), D(600050)), FS.QSS: (D(96700), D(600050)), FS.MFS: (D(48350), D(300000)),
                 FS.HOH: (D(64750), D(566700)), FS.SINGLE: (D(48350), D(533400))}

CTC_PER_CHILD = D(2200)
ODC_PER_DEPENDENT = D(500)
ACTC_PER_CHILD_CAP = D(1700)
# SALT cap for 2025 (IRC 164(b)(7) as amended in July 2025): cap, the MAGI
# where the 30% phase-down starts, and the floor.
SALT_2025 = (D(40000), D(500000), D(10000))
ACTC_EARNED_FLOOR = D(2500)
ACTC_RATE = D("0.15")
CTC_PHASEOUT_START = {FS.MFJ: D(400000)}
CTC_PHASEOUT_DEFAULT = D(200000)
TAX_TABLE_LIMIT = D(100000)


def rate_schedule_tax(taxable: Decimal, status: FS) -> Decimal:
    """Exact tax from the rate schedule, in cents (no rounding)."""
    tax, lower = ZERO, ZERO
    for upper, rate in BRACKETS[status]:
        if taxable <= lower:
            break
        tax += (min(taxable, upper) - lower) * rate
        lower = upper
    return tax


def tax_table_row(taxable: Decimal) -> Tuple[Decimal, Decimal]:
    """Return the [at least, but less than) row of the IRS Tax Table that holds this income."""
    t = D(taxable)
    if t < 5:
        return ZERO, D(5)
    if t < 15:
        return D(5), D(15)
    if t < 25:
        return D(15), D(25)
    width = D(25) if t < 3000 else D(50)
    lo = (t // width) * width
    return lo, lo + width


def tax_table_tax(taxable: Decimal, status: FS) -> Decimal:
    """Tax Table amount: rate-schedule tax at the row midpoint, rounded to whole dollars."""
    lo, hi = tax_table_row(taxable)
    if hi == 5:
        return ZERO
    return whole_dollars(rate_schedule_tax((lo + hi) / 2, status))


def regular_tax(taxable: Decimal, status: FS) -> Decimal:
    """What the 1040 instructions require: Tax Table under $100,000, else the computation worksheet."""
    taxable = D(taxable)
    if taxable <= 0:
        return ZERO
    if taxable < TAX_TABLE_LIMIT:
        return tax_table_tax(taxable, status)
    return whole_dollars(rate_schedule_tax(taxable, status))


def qdcg_tax(taxable: Decimal, qualified: Decimal, status: FS, trace: list | None = None) -> Decimal:
    """Qualified Dividends and Capital Gain Tax Worksheet (no capital gains in Part I scope)."""
    l1, l4 = taxable, min(qualified, taxable)
    l5 = max(ZERO, l1 - l4)
    zero_max, fifteen_max = CG_THRESHOLDS[status]
    l7 = min(l1, zero_max)
    l8 = min(l5, l7)
    l9 = l7 - l8
    l10 = min(l1, l4)
    l12 = l10 - l9
    l14 = min(l1, fifteen_max)
    l16 = max(ZERO, l14 - (l5 + l9))
    l17 = min(l12, l16)
    l18 = l17 * D("0.15")
    l20 = l10 - (l9 + l17)
    l21 = l20 * D("0.20")
    l22 = regular_tax(l5, status)
    l23 = l18 + l21 + l22
    l24 = regular_tax(l1, status)
    result = whole_dollars(min(l23, l24))
    if trace is not None:
        trace.append({"step": "QDCG worksheet", "taxed_at_0": str(l9), "taxed_at_15": str(l17),
                      "taxed_at_20": str(l20), "tax_on_ordinary": str(l22), "result": str(result)})
    return result


@dataclass
class Return1040:
    case_id: str
    wages: Decimal
    taxable_interest: Decimal
    ordinary_dividends: Decimal
    qualified_dividends: Decimal
    total_income: Decimal
    agi: Decimal
    standard_deduction: Decimal
    taxable_income: Decimal
    tax: Decimal
    ctc_odc_nonrefundable: Decimal
    total_tax: Decimal
    withholding: Decimal
    actc_refundable: Decimal
    total_payments: Decimal
    refund: Decimal
    amount_owed: Decimal
    trace: list = field(default_factory=list)

    FIELDS = ("wages", "taxable_interest", "ordinary_dividends", "qualified_dividends", "total_income", "agi",
              "standard_deduction", "taxable_income", "tax", "ctc_odc_nonrefundable", "total_tax", "withholding",
              "actc_refundable", "total_payments", "refund", "amount_owed")

    def as_fields(self) -> Dict[str, int]:
        return {f: int(getattr(self, f)) for f in self.FIELDS}


def _check_scope(c: TaxpayerCase) -> None:
    if c.tax_year != 2025:
        raise OutOfScope("engine implements tax year 2025 only")
    if c.primary_age >= 65 or (c.spouse_age or 0) >= 65 or c.primary_blind or c.spouse_blind:
        raise OutOfScope("age 65+/blind additional deductions and the 2025 senior deduction are not in Part I scope")
    if c.filing_status in (FS.MFS,) and c.dependents:
        raise OutOfScope("MFS with dependents not modelled in Part I")
    if sum(1 for d in c.dependents if d.is_ctc_qualifying_child()) >= 3:
        raise OutOfScope("three or more children may use the alternative ACTC method (Schedule 8812 Part II-B)")
    for x in c.dividends:
        if x.qualified_dividends > x.ordinary_dividends:
            raise ValueError("qualified dividends cannot exceed ordinary dividends (1099-DIV 1b <= 1a)")


def compute(c: TaxpayerCase) -> Return1040:
    _check_scope(c)
    tr: list = []
    st = c.filing_status
    # Form 1040 instructions, "Rounding Off to Whole Dollars": when several amounts are added to figure one
    # line, include cents and round only the total. Each LINE is therefore rounded before lines are added.
    # (Gold-set bug found in Chapter 2: v0.0 of this engine rounded only at the end.)
    wages = whole_dollars(sum((w.wages for w in c.w2s), ZERO))
    interest = whole_dollars(sum((i.interest for i in c.interest), ZERO))
    odiv = whole_dollars(sum((x.ordinary_dividends for x in c.dividends), ZERO))
    qdiv = whole_dollars(sum((x.qualified_dividends for x in c.dividends), ZERO))
    total_income = wages + interest + odiv
    agi = total_income  # no adjustments in Part I scope
    std = STANDARD_DEDUCTION[st]
    taxable = max(ZERO, agi - std)
    tr.append({"step": "income", "wages": str(wages), "interest": str(interest), "ordinary_dividends": str(odiv),
               "agi": str(agi), "standard_deduction": str(std), "taxable_income": str(taxable)})
    if qdiv > 0 and taxable > 0:
        tax = qdcg_tax(taxable, qdiv, st, tr)
    else:
        tax = regular_tax(taxable, st)
        method = "Tax Table" if taxable < TAX_TABLE_LIMIT else "Tax Computation Worksheet"
        tr.append({"step": "tax", "method": method, "tax": str(tax)})

    kids = [d for d in c.dependents if d.is_ctc_qualifying_child()]
    others = [d for d in c.dependents if not d.is_ctc_qualifying_child()]
    gross_credit = CTC_PER_CHILD * len(kids) + ODC_PER_DEPENDENT * len(others)
    start = CTC_PHASEOUT_START.get(st, CTC_PHASEOUT_DEFAULT)
    excess = max(ZERO, agi - start)
    thousands = (excess / 1000).to_integral_value(rounding="ROUND_CEILING")
    reduction = thousands * 50
    credit = max(ZERO, gross_credit - reduction)
    nonref = min(credit, tax)
    total_tax = tax - nonref
    earned = wages
    actc = ZERO
    if kids and credit > nonref:
        actc = min(credit - nonref, ACTC_PER_CHILD_CAP * len(kids),
                   whole_dollars(max(ZERO, earned - ACTC_EARNED_FLOOR) * ACTC_RATE))
    tr.append({"step": "credits", "qualifying_children": len(kids), "other_dependents": len(others),
               "gross_credit": str(gross_credit), "phaseout_reduction": str(reduction),
               "nonrefundable": str(nonref), "actc": str(actc)})
    withholding = whole_dollars(sum((w.federal_withholding for w in c.w2s), ZERO))
    payments = withholding + actc
    refund = max(ZERO, payments - total_tax)
    owed = max(ZERO, total_tax - payments)
    r = Return1040(c.case_id, wages, interest, odiv, qdiv, total_income, agi, std, taxable, tax, nonref, total_tax,
                   withholding, actc, payments, refund, owed, tr)
    for f in Return1040.FIELDS:
        setattr(r, f, whole_dollars(getattr(r, f)))
    return r
