"""Intercompany tie (Chapter 65).

Each intercompany transaction is recorded twice, once by each party, often
in different currencies and on different dates. The tie compares the two
records in the invoice currency, so exchange differences do not hide a
real difference, and checks the amount against the intercompany
agreement's pricing. A transaction one side has booked and the other has
not is the commonest finding at a quarter end.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List, Optional

from ..core.money import D, ZERO


@dataclass(frozen=True)
class ICRecord:
    ref: str                  # the invoice number both sides should carry
    party: str                # who recorded it
    counterparty: str
    currency: str             # invoice currency
    amount: Decimal           # in invoice currency
    period: str               # e.g. "2026-Q4"


@dataclass(frozen=True)
class ICFinding:
    ref: str
    code: str
    message: str
    amount: Decimal = ZERO


def tie(records: List[ICRecord], agreed: Optional[Dict[str, Decimal]] = None,
        tolerance: Decimal = D("1")) -> List[ICFinding]:
    by_ref: Dict[str, List[ICRecord]] = {}
    for r in records:
        by_ref.setdefault(r.ref, []).append(r)
    out = []
    for ref, rs in sorted(by_ref.items()):
        parties = {r.party for r in rs}
        if len(parties) < 2:
            r = rs[0]
            out.append(ICFinding(ref, "ONE-SIDED", f"{ref}: booked by "
                                 f"{r.party} only ({r.currency} {r.amount:,})",
                                 r.amount))
            continue
        a, b = rs[0], rs[1]
        if a.currency != b.currency:
            out.append(ICFinding(ref, "CURRENCY", f"{ref}: {a.party} in "
                                 f"{a.currency}, {b.party} in {b.currency}"))
        elif abs(a.amount - b.amount) > tolerance:
            out.append(ICFinding(ref, "AMOUNT", f"{ref}: {a.party} "
                                 f"{a.amount:,} vs {b.party} {b.amount:,}",
                                 a.amount - b.amount))
        if a.period != b.period:
            out.append(ICFinding(ref, "PERIOD", f"{ref}: {a.party} "
                                 f"{a.period} vs {b.party} {b.period}"))
        if agreed and ref in agreed and abs(a.amount - agreed[ref]) > tolerance:
            out.append(ICFinding(ref, "PRICE", f"{ref}: {a.amount:,} vs "
                                 f"agreement {agreed[ref]:,}",
                                 a.amount - agreed[ref]))
    return out
