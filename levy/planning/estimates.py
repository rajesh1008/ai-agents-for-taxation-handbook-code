"""Estimated-tax underpayment for individuals (IRC 6654; Form 2210).

Regular method only, with withholding treated as paid in four equal parts
on the installment due dates (the Form 2210 default). Later payments are
applied to the earliest unpaid installment. The penalty is simple
interest at the underpayment rate for each rate period (6654(a), 6621),
on a 365- or 366-day year.

Rates for a quarter not yet published must be passed in by the caller
and labelled as an assumption; nothing here guesses a rate.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Tuple

from ..core.money import D, ZERO


@dataclass
class Required:
    current_90: Decimal
    prior_safe: Decimal
    prior_pct: Decimal
    required: Decimal
    basis: str


def required_annual_payment(current_tax: Decimal, prior_tax: Decimal,
                            prior_agi: Decimal, mfs: bool = False,
                            prior_full_year: bool = True) -> Required:
    """6654(d)(1)(B): lesser of 90% of this year's tax or 100% of last
    year's (110% when last year's AGI exceeded $150,000, $75,000 MFS)."""
    cur = (D("0.90") * current_tax).quantize(D("0.01"))
    hi = D(75000) if mfs else D(150000)
    pct = D("1.10") if prior_agi > hi else D("1.00")
    prior = (pct * prior_tax).quantize(D("0.01"))
    if not prior_full_year or prior_tax <= 0:
        return Required(cur, prior, pct, cur, "90% of current year")
    if cur <= prior:
        return Required(cur, prior, pct, cur, "90% of current year")
    return Required(cur, prior, pct, prior,
                    f"{int(pct * 100)}% of prior year")


def owes_under_threshold(total_tax: Decimal, withholding: Decimal) -> bool:
    """6654(e)(1): no addition if tax less withholding is under $1,000."""
    return total_tax - withholding < D(1000)


@dataclass
class Period:
    start: date
    end: date            # inclusive last day the rate applies
    rate: Decimal        # annual, e.g. 0.07
    assumed: bool = False


@dataclass
class Piece:
    installment: int
    amount: Decimal
    start: date
    end: date
    rate: Decimal
    days: int
    penalty: Decimal
    assumed: bool


@dataclass
class Penalty:
    required: Decimal
    installments: List[Decimal]
    underpaid: List[Decimal]
    pieces: List[Piece] = field(default_factory=list)

    @property
    def total(self) -> Decimal:
        return sum((p.penalty for p in self.pieces), ZERO)

    @property
    def assumed_part(self) -> Decimal:
        return sum((p.penalty for p in self.pieces if p.assumed), ZERO)


def _year_days(y: int) -> int:
    return 366 if (y % 4 == 0 and (y % 100 or y % 400 == 0)) else 365


def penalty_regular(required: Decimal, withholding: Decimal,
                    due: List[date], periods: List[Period],
                    end: date,
                    payments: List[Tuple[date, Decimal]] = ()) -> Penalty:
    """Penalty on each installment shortfall from its due date to the
    earlier of payment or `end` (normally the return's due date)."""
    n = len(due)
    each = (required / n).quantize(D("0.01"))
    inst = [each] * n
    paid_wh = (withholding / n).quantize(D("0.01"))
    # credits available on each due date: withholding share + payments
    credits = [paid_wh] * n
    later = []
    for d, amt in payments:
        k = next((i for i, x in enumerate(due) if d <= x), None)
        if k is None:
            later.append((d, amt))
        else:
            credits[k] += amt
    # carry excess forward, shortfalls remain open until covered
    open_short: List[List] = []      # [installment, amount, since]
    carry = ZERO
    underpaid = []
    for i in range(n):
        avail = credits[i] + carry
        carry = ZERO
        # pay old shortfalls first (FIFO)
        for s in open_short:
            if avail <= 0:
                break
            if s[1] > 0:
                use = min(avail, s[1])
                s.append((due[i], use))
                s[1] -= use
                avail -= use
        if avail >= inst[i]:
            carry = avail - inst[i]
            underpaid.append(ZERO)
        else:
            short = inst[i] - avail
            underpaid.append(short)
            open_short.append([i + 1, short, due[i]])
    for d, amt in later:
        for s in open_short:
            if amt <= 0:
                break
            if s[1] > 0:
                use = min(amt, s[1])
                s.append((d, use))
                s[1] -= use
                amt -= use
    out = Penalty(required, inst, underpaid)
    for s in open_short:
        k, since = s[0], s[2]
        segs = [(x[0], x[1]) for x in s[3:]]
        if s[1] > 0:
            segs.append((end, s[1]))
        for stop, amt in segs:
            for p in periods:
                a = max(since + timedelta(days=1), p.start)
                b = min(stop, p.end)
                if a > b:
                    continue
                days = (b - a).days + 1
                pen = (amt * p.rate * days / _year_days(a.year)
                       ).quantize(D("0.01"), ROUND_HALF_UP)
                out.pieces.append(Piece(k, amt, a, b, p.rate, days, pen,
                                        p.assumed))
    return out
