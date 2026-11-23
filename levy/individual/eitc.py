"""Earned income tax credit, TY2025: eligibility as a decision tree, then the amount.

Parameters: Rev. Proc. 2024-40 s.3.06 (earned income amounts, maximum credits, phase-out
thresholds, investment income limit $11,950). Phase-in and phase-out rates: IRC s.32(b)(1).
The IRS EIC Table computes the credit at the midpoint of $50 bands (as the Tax Table does
for tax). Where a band contains a breakpoint (the earned income amount or the phase-out
threshold), the table uses the breakpoint itself; `amount` does the same, and the tests check
it against rows of the 2025 table.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import List, Optional, Tuple

from ..core.money import D, ZERO, whole_dollars

# children: (earned income amount, max credit, phase-in rate, phase-out rate,
#            threshold MFJ, threshold other)
PARAMS = {0: (D(8490), D(649), D("0.0765"), D("0.0765"), D(17730), D(10620)),
          1: (D(12730), D(4328), D("0.34"), D("0.1598"), D(30470), D(23350)),
          2: (D(17880), D(7152), D("0.40"), D("0.2106"), D(30470), D(23350)),
          3: (D(17880), D(8046), D("0.45"), D("0.2106"), D(30470), D(23350))}
INVESTMENT_LIMIT = D(11950)


@dataclass
class Child:
    name: str
    age: int
    relationship_ok: bool = True     # son, daughter, stepchild, sibling, descendant...
    months_with_taxpayer: int = 12   # in the US
    student: bool = False
    disabled: bool = False
    valid_ssn: bool = True


@dataclass
class Claim:
    filing_status: str               # "mfj", "single", "hoh", "mfs"
    earned_income: Decimal
    agi: Decimal
    investment_income: Decimal
    taxpayer_age: int
    spouse_age: Optional[int] = None
    valid_ssns: bool = True
    claimed_as_dependent: bool = False
    foreign_earned_income_exclusion: bool = False
    children: Tuple[Child, ...] = ()
    mfs_separated_rule: bool = False


def qualifying(c: Child) -> Tuple[bool, str]:
    if not c.relationship_ok:
        return False, f"{c.name}: relationship test fails"
    if not (c.age < 19 or (c.student and c.age < 24) or c.disabled):
        return False, f"{c.name}: age test fails ({c.age})"
    if c.months_with_taxpayer <= 6:
        return False, f"{c.name}: lived with taxpayer half the year or less"
    if not c.valid_ssn:
        return False, f"{c.name}: no SSN valid for employment (counts as no child)"
    return True, f"{c.name}: qualifying child"


def eligible(k: Claim) -> Tuple[bool, List[str], int]:
    """Walk the tree in the order the instructions do; return (ok, reasons, n_children)."""
    why = []
    if not k.valid_ssns:
        return False, ["taxpayer (and spouse) need SSNs valid for employment"], 0
    if k.filing_status == "mfs" and not k.mfs_separated_rule:
        return False, ["married filing separately without the separated-spouse rule"], 0
    if k.foreign_earned_income_exclusion:
        return False, ["Form 2555 filed"], 0
    if k.investment_income > INVESTMENT_LIMIT:
        return False, [f"investment income {k.investment_income} > {INVESTMENT_LIMIT}"], 0
    if k.earned_income <= 0:
        return False, ["no earned income"], 0
    kids = []
    for c in k.children:
        ok, r = qualifying(c)
        why.append(r)
        kids.append(ok)
    n = min(3, sum(kids))
    if n == 0:
        ages = [k.taxpayer_age] + ([k.spouse_age] if k.spouse_age is not None else [])
        if not any(25 <= a <= 64 for a in ages):
            return False, why + ["no qualifying child and no one aged 25-64"], 0
        if k.claimed_as_dependent:
            return False, why + ["can be claimed as someone's dependent"], 0
    return True, why, n


def _mid(x: Decimal) -> Decimal:
    """Midpoint of the $50 band containing x (EIC Table convention)."""
    if x <= 0:
        return ZERO
    lo = (x // 50) * 50
    return lo + 25


def _at(x: Decimal, breakpoint: Decimal) -> Decimal:
    """Table value for x: the band midpoint, or the breakpoint if it lies inside the band."""
    if x <= 0:
        return ZERO
    lo = (x // 50) * 50
    return breakpoint if lo < breakpoint < lo + 50 else lo + 25


def amount(k: Claim) -> Tuple[Decimal, List[str]]:
    ok, why, n = eligible(k)
    if not ok:
        return ZERO, why
    ei_amt, max_cr, rin, rout, th_mfj, th_other = PARAMS[n]
    th = th_mfj if k.filing_status == "mfj" else th_other
    ei = _at(k.earned_income, ei_amt)
    credit = min(max_cr, ei * rin)
    base = max(_at(k.agi, th), _at(k.earned_income, th)) if k.agi >= th else _at(k.earned_income, th)
    credit = max(ZERO, credit - max(ZERO, base - th) * rout)
    return whole_dollars(credit), why + [f"{n} qualifying child(ren)"]
