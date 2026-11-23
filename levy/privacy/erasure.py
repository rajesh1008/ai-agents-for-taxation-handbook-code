"""Erasure requests against retention duties (Chapter 53).

GDPR Art. 17(3)(b) keeps data needed for a legal obligation under
Union or Member State law. A US retention duty (26 U.S.C. 6107(b),
Form 8879 retention) is neither, so for a data subject covered by the
GDPR the firm relies instead on Art. 17(3)(e), the establishment,
exercise or defence of legal claims, for records it needs to support
the return during the assessment period. Derived stores have no such
need once the client relationship ends. For clients outside the GDPR,
the US duties apply directly. DPDP s.12(3) erasure does not reach
out-of-India principals under s.17(1)(d).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Dict, List

DERIVED = {"model_cache", "vector_index", "shadow_log",
           "pune_viewer_cache"}


@dataclass(frozen=True)
class Holding:
    store: str
    until: date        # end of the US retention or claims period
    basis: str


@dataclass(frozen=True)
class Decision:
    store: str
    action: str        # "erase" or "keep"
    ground: str


def decide(holdings: List[Holding], gdpr: bool, today: date,
           law: str = "Union or Member State law") -> List[Decision]:
    out = []
    for h in holdings:
        if h.store in DERIVED:
            out.append(Decision(h.store, "erase",
                                "no purpose after relationship ends"))
            continue
        if today > h.until:
            out.append(Decision(h.store, "erase", "period ended"))
            continue
        if gdpr:
            ground = ("Art. 17(3)(e) defence of legal claims to "
                      f"{h.until.isoformat()}; US duty ({h.basis}) "
                      f"is not {law}")
        else:
            ground = f"{h.basis} to {h.until.isoformat()}"
        out.append(Decision(h.store, "keep", ground))
    return out


def summary(ds: List[Decision]) -> Dict[str, int]:
    s: Dict[str, int] = {}
    for d in ds:
        s[d.action] = s.get(d.action, 0) + 1
    return s
