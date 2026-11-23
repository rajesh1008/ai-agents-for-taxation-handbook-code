"""Prior-year line variance for review."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List

from ..core.money import D, ZERO


@dataclass
class Variance:
    line: str
    current: Decimal
    prior: Decimal
    delta: Decimal
    pct: Decimal | None  # None if prior is 0


def prior_year_variance(current: Dict[str, Decimal],
                        prior: Dict[str, Decimal],
                        threshold_pct: Decimal = D("0.20"),
                        threshold_abs: Decimal = D(2000)
                        ) -> List[Variance]:
    """Lines whose absolute change exceeds threshold_abs and relative
    change exceeds threshold_pct (when prior != 0)."""
    out = []
    keys = sorted(set(current) | set(prior))
    for k in keys:
        c, p = current.get(k, ZERO), prior.get(k, ZERO)
        delta = c - p
        if abs(delta) < threshold_abs:
            continue
        pct = None if p == 0 else (delta / abs(p))
        if pct is None or abs(pct) >= threshold_pct:
            out.append(Variance(k, c, p, delta, pct))
    return out
