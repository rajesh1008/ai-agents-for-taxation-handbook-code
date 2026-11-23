"""Access review for 16 CFR 314.4(c)(1), (c)(5) (Chapter 52).

Compares the people roster with every grant on every system, the way
an auditor tests access: leavers whose access stayed open, revoked
late, grants with no owner, individuals without MFA, and agent
credentials. The rule requires MFA for "any individual"; an agent
is not an individual, so its credential needs a control the
Qualified Individual approves in writing as reasonably equivalent
(Ashgrove: host binding and short grants, Chapters 46 and 50).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Dict, Iterable, List, Optional


@dataclass(frozen=True)
class Person:
    id: str
    left_on: Optional[date] = None


@dataclass(frozen=True)
class Grant:
    principal: str
    system: str
    kind: str                 # "human" or "agent"
    revoked_on: Optional[date] = None
    owner: Optional[str] = None
    mfa: bool = False
    qi_approved: bool = False  # written approval of an equivalent


@dataclass(frozen=True)
class Exception_:
    kind: str
    principal: str
    system: str
    days: int = 0


def review(people: Iterable[Person], grants: Iterable[Grant],
           today: date, grace_days: int = 1) -> List[Exception_]:
    ppl: Dict[str, Person] = {p.id: p for p in people}
    out: List[Exception_] = []
    for g in grants:
        if g.kind == "agent":
            if not g.owner or g.owner not in ppl or \
               ppl[g.owner].left_on:
                out.append(Exception_("agent without current owner",
                                      g.principal, g.system))
            if not g.qi_approved and g.revoked_on is None:
                out.append(Exception_("agent without approved "
                                      "equivalent", g.principal,
                                      g.system))
            continue
        p = ppl.get(g.principal)
        if p is None:
            out.append(Exception_("grant for unknown person",
                                  g.principal, g.system))
            continue
        if p.left_on:
            if g.revoked_on is None:
                out.append(Exception_("leaver still active",
                                      g.principal, g.system,
                                      (today - p.left_on).days))
            elif (g.revoked_on - p.left_on).days > grace_days:
                out.append(Exception_("revoked late", g.principal,
                                      g.system,
                                      (g.revoked_on - p.left_on).days))
        if g.revoked_on is None and not g.mfa:
            out.append(Exception_("no MFA", g.principal, g.system))
    return out
