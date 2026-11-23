"""A jurisdiction-neutral progressive schedule: the 'base x rate' shape of Chapter 3."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from typing import List, Optional, Tuple
from .money import D, ZERO


@dataclass(frozen=True)
class Band:
    upper: Optional[Decimal]   # None = no upper limit
    rate: Decimal


@dataclass(frozen=True)
class Schedule:
    name: str
    currency: str
    bands: Tuple[Band, ...]
    source: str

    def tax(self, base) -> Decimal:
        base, lower, total = D(base), ZERO, ZERO
        for b in self.bands:
            if base <= lower:
                break
            top = base if b.upper is None else min(base, b.upper)
            total += (top - lower) * b.rate
            if b.upper is None:
                break
            lower = b.upper
        return total

    def explain(self, base) -> List[str]:
        base, lower, out = D(base), ZERO, []
        for b in self.bands:
            if base <= lower:
                break
            top = base if b.upper is None else min(base, b.upper)
            out.append(f"{self.currency}{lower:,.0f}-{top:,.0f} "
                       f"at {b.rate * 100:.0f}% = "
                       f"{self.currency}{(top - lower) * b.rate:,.2f}")
            if b.upper is None:
                break
            lower = b.upper
        return out


def bands(*pairs) -> Tuple[Band, ...]:
    return tuple(Band(None if u is None else D(u), D(r)) for u, r in pairs)
