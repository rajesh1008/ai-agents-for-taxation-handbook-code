"""Control crosswalk (Chapter 52).

Each firm control is mapped to the Safeguards Rule elements it meets
and to the SOC 2 common criteria, ISO/IEC 27001:2022 Annex A controls
and ISO/IEC 42001:2023 Annex A control objectives it supports. The
mapping is the firm's judgement, reviewed by its auditor; the code
only keeps it consistent and finds what is missing.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Dict, Iterable, List

from levy.compliance.safeguards import ELEMENTS


@dataclass(frozen=True)
class Control:
    id: str
    what: str
    path: str = ""          # code path, or "" for a procedure
    ftc: tuple = ()         # 314.4 element keys
    soc2: tuple = ()        # e.g. "CC6.1"
    iso27001: tuple = ()    # e.g. "8.5"
    iso42001: tuple = ()    # objective, e.g. "A.7"
    status: str = "in place"   # or "planned"


def uncovered(controls: Iterable[Control],
              required: Iterable[str]) -> List[str]:
    have = {e for c in controls if c.status == "in place"
            for e in c.ftc}
    return [e for e in required if e not in have]


def matrix(controls: Iterable[Control]) -> Dict[str, Dict[str, int]]:
    """Per FTC element, how many controls touch each framework."""
    out: Dict[str, Dict[str, int]] = {}
    for e in ELEMENTS:
        cs = [c for c in controls if e in c.ftc]
        out[e] = {"controls": len(cs),
                  "soc2": len({x for c in cs for x in c.soc2}),
                  "iso27001": len({x for c in cs
                                   for x in c.iso27001}),
                  "iso42001": len({x for c in cs
                                   for x in c.iso42001})}
    return out


def objectives_uncovered(controls: Iterable[Control],
                         objectives: Iterable[str]) -> List[str]:
    have = {o for c in controls if c.status == "in place"
            for o in c.iso42001}
    return [o for o in objectives if o not in have]


def reuse(controls: Iterable[Control]) -> Counter:
    """How many frameworks each control serves (0-4)."""
    n = Counter()
    for c in controls:
        n[c.id] = sum(bool(x) for x in (c.ftc, c.soc2, c.iso27001,
                                        c.iso42001))
    return n
