"""Taxpayer additions to tax, interest and preparer penalties (US).

- Failure to file (6651(a)(1)): 5% of the net amount due per month or part month, max 25%;
  reduced by the failure-to-pay penalty for months both apply; for a return more than 60 days
  late, at least the lesser of the floor or 100% of the tax ($525 for returns due in 2026,
  $535 for returns due in 2027; Rev. Procs. 2024-40, 2025-32).
- Failure to pay (6651(a)(2)): 0.5% per month or part month, max 25%. An extension of time to
  file is not an extension of time to pay.
- Interest (6601, 6621, 6622): the underpayment rate set each quarter, compounded daily.
- Preparer (6694): unreasonable position, greater of $1,000 or 50% of income derived;
  willful or reckless, greater of $5,000 or 75%. 6695(g) due diligence: $650 per failure for
  returns filed in 2026, $665 in 2027.
"""
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, Tuple

from ..core.money import D, cents

# Underpayment rate for non-corporate taxpayers by (year, quarter); IRS quarterly releases.
UNDERPAYMENT_RATE: Dict[Tuple[int, int], Decimal] = {
    (2024, 1): D("0.08"), (2024, 2): D("0.08"), (2024, 3): D("0.08"), (2024, 4): D("0.08"),
    (2025, 1): D("0.07"), (2025, 2): D("0.07"), (2025, 3): D("0.07"), (2025, 4): D("0.07"),
    (2026, 1): D("0.07"), (2026, 2): D("0.06"), (2026, 3): D("0.07"), (2026, 4): D("0.07"),
}
MIN_FTF = {2026: D(525), 2027: D(535)}
DUE_DILIGENCE_6695G = {2026: D(650), 2027: D(665)}


def months_or_part(start: date, end: date) -> int:
    """Number of months or fractions of a month from start (exclusive) to end."""
    if end <= start:
        return 0
    n, d = 0, start
    while d < end:
        n += 1
        m = d.month + 1
        y = d.year + (m > 12)
        m = m - 12 if m > 12 else m
        try:
            d = d.replace(year=y, month=m)
        except ValueError:            # e.g. 31 Jan -> end of Feb
            d = (date(y, m % 12 + 1, 1) if m < 12 else date(y + 1, 1, 1)) - timedelta(1)
    return n


def failure_to_pay(unpaid: Decimal, due: date, paid: date) -> Decimal:
    return cents(unpaid * min(D("0.005") * months_or_part(due, paid), D("0.25")))


def failure_to_file(net_due: Decimal, due: date, filed: date, ftp_months: int = 0,
                    tax_shown: Decimal = None) -> Decimal:
    m = months_or_part(due, filed)
    rate = min(D("0.05") * m, D("0.25"))
    overlap = min(m, ftp_months, 5)
    pen = net_due * rate - net_due * D("0.005") * overlap
    if (filed - due).days > 60:
        floor = min(MIN_FTF.get(due.year, MIN_FTF[2027]),
                    tax_shown if tax_shown is not None else net_due)
        pen = max(pen, floor)
    return cents(max(pen, D(0)))


def interest(amount: Decimal, start: date, end: date) -> Decimal:
    """Daily compounding at the quarterly underpayment rate, interest on interest included."""
    bal = D(amount)
    d = start
    while d < end:
        q = (d.month - 1) // 3 + 1
        rate = UNDERPAYMENT_RATE[(d.year, q)]
        days_in_year = 366 if (d.year % 4 == 0 and (d.year % 100 or d.year % 400 == 0)) \
            else 365
        bal *= 1 + rate / days_in_year
        d += timedelta(days=1)
    return cents(bal - amount)


def preparer_6694(income_derived: Decimal, willful: bool = False) -> Decimal:
    if willful:
        return max(D(5000), income_derived * D("0.75"))
    return max(D(1000), income_derived * D("0.50"))


def due_diligence_6695g(failures: int, filed_year: int) -> Decimal:
    return DUE_DILIGENCE_6695G[filed_year] * failures


def failure_to_deposit(amount: Decimal, days_late: int) -> Decimal:
    """IRC 6656: 2% (1-5 days late), 5% (6-15), 10% (more than 15). The 15% tier after an
    IRS demand is not modelled."""
    if days_late <= 0:
        return D(0)
    rate = D("0.02") if days_late <= 5 else D("0.05") if days_late <= 15 else D("0.10")
    return cents(amount * rate)


def first_time_abatement(penalties_prior_3_years: int, all_returns_filed: bool,
                         paid_or_arranged: bool) -> dict:
    """IRS administrative waiver conditions (IRM 20.1.1). Returns the test, never a request:
    whether to use it is a person's decision, because it is available once per window."""
    ok = penalties_prior_3_years == 0 and all_returns_filed and paid_or_arranged
    return {"conditions_met": ok, "decision": "person",
            "note": "using it now makes it unavailable for three years"}
