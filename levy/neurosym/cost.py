"""Price a tax answer the way Jurayj, Holzenberger and Van Durme (AAAI 2026) do.

For each case, with true liability y and prediction p (dy = y - p):
  overstatement  (dy < 0):                      cost = -dy (the excess paid)
  substantial understatement (dy > max(5000, 0.1*y)): cost = 0.2 * dy
  abstention:                                   cost = $270
  otherwise:                                    cost = 0
The mean over cases is the break-even price of a service that bears its own
errors. Like the paper, this ignores interest and the tax itself on an
understatement, which the taxpayer owes in any case.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable, Optional, Tuple

ABSTAIN_COST = Decimal(270)


def case_cost(true: Decimal, pred: Optional[Decimal]) -> Decimal:
    if pred is None:
        return ABSTAIN_COST
    dy = Decimal(true) - Decimal(pred)
    if dy < 0:
        return -dy
    if dy > max(Decimal(5000), Decimal("0.1") * Decimal(true)):
        return Decimal("0.2") * dy
    return Decimal(0)


@dataclass
class Tally:
    correct: int = 0
    incorrect: int = 0
    abstained: int = 0
    total_cost: Decimal = Decimal(0)

    @property
    def n(self):
        return self.correct + self.incorrect + self.abstained

    @property
    def break_even(self) -> Decimal:
        return (self.total_cost / self.n).quantize(Decimal("0.01")) if self.n else Decimal(0)


def tally(pairs: Iterable[Tuple[Decimal, Optional[Decimal]]], tol=Decimal(0)) -> Tally:
    t = Tally()
    for true, pred in pairs:
        t.total_cost += case_cost(true, pred)
        if pred is None:
            t.abstained += 1
        elif abs(Decimal(true) - Decimal(pred)) <= tol:
            t.correct += 1
        else:
            t.incorrect += 1
    return t
