"""The written information security plan as data (Chapter 52).

A plan states what the firm holds, where, who may touch it and which
service providers receive it. drift() compares those statements with
the system as built (Chapter 44's threat model plus later stores) and
lists every difference. A plan that drifts describes another firm.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Set


@dataclass
class Plan:
    version: str
    reviewed: date
    qualified_individual: str
    inventory: Set[str]              # systems and stores
    providers: Set[str]              # service providers
    principals: Set[str]             # who or what may access data
    mfa_scope: str                   # "all individuals", ...
    sections: Set[str] = field(default_factory=set)


@dataclass
class System:
    stores: Set[str]
    processes: Set[str]
    agents: Set[str]
    providers: Set[str]
    offices: Set[str]


@dataclass(frozen=True)
class Drift:
    kind: str
    item: str


def drift(p: Plan, s: System, today: date,
          max_age_days: int = 365) -> List[Drift]:
    out: List[Drift] = []
    built = s.stores | s.processes
    for x in sorted(built - p.inventory):
        out.append(Drift("system not in plan", x))
    for x in sorted(p.inventory - built - s.offices):
        out.append(Drift("plan lists retired system", x))
    for x in sorted(s.agents - p.principals):
        out.append(Drift("agent not in plan", x))
    for x in sorted(s.providers - p.providers):
        out.append(Drift("provider not in plan", x))
    for x in sorted(s.offices - p.inventory):
        out.append(Drift("office not in scope", x))
    if s.agents and "agents" not in p.mfa_scope:
        out.append(Drift("MFA scope silent on agents", p.mfa_scope))
    if (today - p.reviewed).days > max_age_days:
        out.append(Drift("plan not reviewed",
                         f"{(today - p.reviewed).days} days"))
    return out
