"""Tie RSU vest income on the vest statements to the W-2.

Basis for shares from an RSU vest is the amount included in income
(Treas. Reg. 1.83-4(b)), and the broker usually reports it as zero. The
preparer replaces it with the vest-date value from the vest statements.
That only holds if payroll included the same value in box 1. Box 14 is
optional and informational, but when the employer fills it, the two
should agree; a gap means one of them is wrong and the basis on Form
8949 may be wrong with it.
"""
from __future__ import annotations
from decimal import Decimal
from typing import List

from ..core.money import D
from ..individual.facts import Household
from .diagnostics import Flag, Severity


def vest_income(h: Household) -> Decimal:
    return sum((v.shares * v.fmv_per_share for v in h.vests), D(0))


def rsu_tie(h: Household, tolerance: Decimal = D(1),
            payroll_confirmed: Decimal = None) -> List[Flag]:
    """payroll_confirmed: the RSU income the employer's payroll confirms
    is in box 1, in writing. When it equals the vest statements, the gap
    is closed with an INFO flag that keeps the evidence on the record."""
    flags = []
    vest = vest_income(h)
    if payroll_confirmed is not None and abs(payroll_confirmed - vest) <= tolerance:
        return [Flag("RSU_TIE_RESOLVED", Severity.INFO,
                     f"payroll confirms {payroll_confirmed} of RSU income in "
                     f"box 1; vest statements {vest}", "1a wages")]
    box14 = sum((w.box14.get("RSU", D(0)) for w in h.w2s), D(0))
    if vest and not box14:
        flags.append(Flag("RSU_NO_BOX14", Severity.INFO,
                          f"vest income {vest} has no W-2 box 14 figure to "
                          f"tie to; confirm box 1 with payroll", "1a wages"))
    elif vest and abs(vest - box14) > tolerance:
        flags.append(Flag("RSU_TIE", Severity.WARN,
                          f"vest statements total {vest}; W-2 box 14 RSU "
                          f"is {box14}; difference {vest - box14}",
                          "7 capital gain or (loss)", vest - box14))
    return flags
