"""Book-to-tax differences and the Schedule M-1 for Form 1120-S (Chapter 6).

On Form 1120-S, Schedule M-1 reconciles book net income to Schedule K line 18
(the sum of income and deduction items passed through to shareholders), not to
page 1 line 22.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from levy.core.money import ZERO, whole_dollars


@dataclass(frozen=True)
class Difference:
    name: str
    amount: object        # positive = book expense larger than tax (adds back)
    kind: str             # "permanent" or "temporary"
    m1_line: str          # "3a", "3b", "3other", "5", "6a", "6other"
    authority: str


@dataclass
class M1:
    book_net_income: object
    diffs: List[Difference] = field(default_factory=list)

    def lines(self) -> Dict[str, object]:
        l1 = whole_dollars(self.book_net_income)
        l2 = ZERO
        l3 = sum((whole_dollars(d.amount) for d in self.diffs if d.m1_line.startswith("3")), ZERO)
        l4 = l1 + l2 + l3
        l5 = sum((whole_dollars(d.amount) for d in self.diffs if d.m1_line.startswith("5")), ZERO)
        l6 = sum((whole_dollars(d.amount) for d in self.diffs if d.m1_line.startswith("6")), ZERO)
        l7 = l5 + l6
        return {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7, "8": l4 - l7}


def meals_disallowance(meals_book: object, rate: str = "0.50") -> object:
    """Business meals generally 50% deductible (IRC 274(n)); the rest is permanent."""
    from levy.core.money import D, cents
    return cents(D(meals_book) * (1 - D(rate)))
