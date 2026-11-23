"""Disposal under 16 CFR 314.4(c)(6) (Chapter 52).

Customer information is disposed of no later than two years after it
was last used for the customer, unless needed for business operations
or another legitimate business purpose, required by law, or targeted
disposal is not reasonably feasible. Each store names the retention
basis it relies on; a record past the window with no basis is a
finding. Bases used here: 26 U.S.C. 6107(b) (a copy or list of
returns for three years after the close of the return period),
Form 8879 retention (three years, IRS Publication 1345), 31 CFR
10.29(c) (conflict consents, 36 months after the representation),
and the firm's own written business-purpose policy.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date
from typing import Dict, Iterable, List, Optional

WINDOW_DAYS = 730


@dataclass(frozen=True)
class Record:
    store: str
    client: str
    last_used: date
    basis_until: Optional[date] = None   # retention basis expires
    basis: str = ""


def past_due(records: Iterable[Record], today: date) -> List[Record]:
    out = []
    for r in records:
        if (today - r.last_used).days <= WINDOW_DAYS:
            continue
        if r.basis_until and today <= r.basis_until:
            continue
        out.append(r)
    return out


def by_store(rs: Iterable[Record]) -> Dict[str, int]:
    return dict(Counter(r.store for r in rs))
