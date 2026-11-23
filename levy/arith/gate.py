"""The recompute-and-compare gate (Chapter 35).

A draft that states a tax amount passes only if:
1. the stated amount equals the engine's, under the form's rounding;
2. no expression in the working fails to recompute;
3. a stated answer exists at all.
The gate never repairs a draft. It fails closed and returns the
engine's number for the person or the drafting step to use.
"""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import List, Optional

from levy.core.money import D
from .rounding import round_by
from .verifier import expressions, final_amount


@dataclass
class Verdict:
    passed: bool
    engine: Decimal
    stated: Optional[Decimal]
    reasons: List[str] = field(default_factory=list)


def gate(text, engine_amount, rule="US_WHOLE_DOLLAR", where="final"):
    from levy.correctness.detect import headline_amount
    engine = round_by(rule, engine_amount)
    stated = final_amount(text) if where == "final" else \
        headline_amount(text)
    reasons = []
    if stated is None:
        reasons.append("no stated amount")
    elif round_by(rule, stated) != engine:
        reasons.append(f"stated {stated} != engine {engine}")
    bad = expressions(text)
    if bad:
        reasons.append(f"{len(bad)} expression(s) do not recompute")
    return Verdict(not reasons, engine, stated, reasons)
