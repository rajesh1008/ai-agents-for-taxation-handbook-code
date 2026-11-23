"""Form 941 line 7, fractions of cents, as a derivation (Chapter 35).

Lines 5a to 5c compute Social Security and Medicare tax on the
quarter's wages at the combined rates. The employee share actually
withheld was rounded per payment. Line 7 is the difference between
what was withheld and the employee half of the line 5 computation.
"""
from decimal import Decimal

from levy.core.money import D
from .rounding import round_by

SS, MED = D("0.062"), D("0.0145")


def line7(payments):
    """payments: iterable of (ss_wages, medicare_wages) per payment.
    Returns (line7, withheld, computed_employee_share)."""
    ss_w = med_w = withheld = Decimal(0)
    for ss, med in payments:
        ss, med = D(ss), D(med)
        withheld += round_by("US_CENTS", ss * SS) + \
            round_by("US_CENTS", med * MED)
        ss_w += ss
        med_w += med
    share = round_by("US_CENTS", ss_w * SS) + \
        round_by("US_CENTS", med_w * MED)
    return withheld - share, withheld, share
