"""Estimated tax for individuals (Form 1040-ES) and the required annual payment.

IRC 6654(d): the required annual payment is the lesser of 90% of this year's tax and 100% of
last year's (110% if last year's AGI was over $150,000, $75,000 MFS), paid in four equal
instalments due 15 April, 15 June, 15 September and 15 January (moved to the next business day
when they fall on a weekend or holiday). Withholding counts as paid evenly through the year.
"""
from datetime import date, timedelta
from decimal import Decimal
from typing import List, Tuple

from ..core.money import D, ZERO, whole_dollars


def due_dates(year: int) -> List[date]:
    raw = [date(year, 4, 15), date(year, 6, 15), date(year, 9, 15), date(year + 1, 1, 15)]
    out = []
    for d in raw:
        while d.weekday() >= 5:          # Saturday, Sunday (federal holidays not modelled)
            d += timedelta(days=1)
        out.append(d)
    return out


def required_annual(this_year_tax: Decimal, prior_year_tax: Decimal, prior_agi: Decimal,
                    mfs: bool = False) -> Tuple[Decimal, str]:
    hi = prior_agi > (D(75000) if mfs else D(150000))
    prior = prior_year_tax * (D("1.10") if hi else D(1))
    current = this_year_tax * D("0.90")
    if prior_year_tax > 0 and prior <= current:
        return whole_dollars(prior), ("110%" if hi else "100%") + " of prior-year tax"
    return whole_dollars(current), "90% of current-year tax"


def instalments(required: Decimal, withholding: Decimal, year: int) -> List[Tuple[date, Decimal]]:
    need = max(ZERO, required - withholding)
    q = whole_dollars(need / 4)
    amounts = [q, q, q, need - 3 * q]
    return list(zip(due_dates(year), amounts))
