"""Indiana Form ST-103, the sales and use tax return.

Lines follow the DOR's "Instructions for Completing Form ST-103"
(st-103inst.pdf): 1 total sales; 2 exemptions/deductions; 3
excluded sales (collection falls on another party, such as a
marketplace facilitator); 4 taxable = 1 - (2 + 3); 5 tax at 7%;
6 collection allowance, only if filed and paid on time; 7 use tax;
8 interest and 9 penalty if late (10% of lines 5+7 or $5, whichever
is greater); 10 payments made; 11 amount due = 5+7+8+9-6-10.
Collection allowance: IC 6-2.5-6-10 (0.73% / 0.53% / 0.26% by the
liability for the state fiscal year ending 30 June of the previous
calendar year: up to $60,000; over $60,000 to $600,000; above).
Due: 20th of the next month for early filers (average monthly
liability of $1,000 or more in that fiscal year), otherwise the
30th; a weekend or holiday moves to the next business day (DOR
filing deadlines page). Holidays are not modelled.
Interest is left to the caller (the rate is in Departmental Notice
#3 and changes yearly).
"""
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from ..core.money import D, ZERO, cents

RATE = D("0.07")


def allowance_rate(prior_fy_liability: Decimal) -> Decimal:
    if prior_fy_liability <= D(60000):
        return D("0.0073")
    if prior_fy_liability <= D(600000):
        return D("0.0053")
    return D("0.0026")


def due_date(year: int, month: int, prior_fy_liability: Decimal
             ) -> date:
    early = prior_fy_liability / 12 >= D(1000)
    ny, nm = (year + 1, 1) if month == 12 else (year, month + 1)
    d = date(ny, nm, 20 if early else 30)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


@dataclass
class ST103:
    total_sales: Decimal
    exempt_deductions: Decimal
    excluded_sales: Decimal
    use_tax_base: Decimal
    prior_fy_liability: Decimal
    payments_made: Decimal = ZERO
    days_late: int = 0
    interest: Decimal = ZERO

    def lines(self):
        l4 = self.total_sales - (self.exempt_deductions
                                 + self.excluded_sales)
        l5 = cents(l4 * RATE)
        l7 = cents(self.use_tax_base * RATE)
        on_time = self.days_late == 0
        l6 = cents(l5 * allowance_rate(self.prior_fy_liability)) \
            if on_time else ZERO
        l9 = ZERO if on_time else max(cents((l5 + l7) * D("0.10")),
                                      D(5))
        l8 = ZERO if on_time else self.interest
        l11 = l5 + l7 + l8 + l9 - l6 - self.payments_made
        return {"1": self.total_sales, "2": self.exempt_deductions,
                "3": self.excluded_sales, "4": l4, "5": l5, "6": l6,
                "7": l7, "8": l8, "9": l9,
                "10": self.payments_made, "11": l11}
