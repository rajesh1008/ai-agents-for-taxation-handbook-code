"""Combine two answers; accept only when they agree, otherwise abstain."""
from __future__ import annotations

from decimal import Decimal
from typing import Optional


def agree(a: Optional[Decimal], b: Optional[Decimal], tol=Decimal(0)) -> Optional[Decimal]:
    if a is None or b is None:
        return None
    return a if abs(a - b) <= tol else None
