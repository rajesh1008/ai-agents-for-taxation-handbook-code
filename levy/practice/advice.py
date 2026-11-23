"""Written advice checks under 31 CFR 10.37 (Chapter 51).

A memo is checked as a structure: assumptions with their basis, facts
with their source, authorities with whether a person verified them and
which facts they are applied to, and the reliance the memo places on
others. Rules: 10.37(a)(2)(i)-(vi), (a)(3), (b); 10.22(b) presumes due
diligence only for reliance on another person, and AI is not a person
(OPR director, reported Nov 2026); OPR 2026-19 on checking citations.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional

LOTTERY = re.compile(
    r"(unlikely to be (audited|examined|selected|raised|noticed|"
    r"questioned)|audit (risk|rate|odds) (is|are) (low|small)|"
    r"low (chance|odds|likelihood) of (an )?(audit|exam)|"
    r"irs rarely|seldom (audit|examine)|won'?t be (noticed|caught))",
    re.I)


@dataclass(frozen=True)
class Assumption:
    text: str
    basis: Optional[str]


@dataclass(frozen=True)
class Fact:
    id: str
    text: str
    source: Optional[str]
    contradicted_by: Optional[str] = None


@dataclass(frozen=True)
class Authority:
    cite: str
    verified_by: Optional[str]     # a person, after reading it
    applied_to: tuple = ()         # fact ids


@dataclass(frozen=True)
class Reliance:
    on: str
    kind: str                      # "person", "client" or "model"
    verified_by: Optional[str] = None


@dataclass
class Memo:
    title: str
    body: str
    assumptions: List[Assumption] = field(default_factory=list)
    facts: List[Fact] = field(default_factory=list)
    authorities: List[Authority] = field(default_factory=list)
    reliance: List[Reliance] = field(default_factory=list)


def check(m: Memo) -> List[str]:
    p = []
    for a in m.assumptions:
        if not a.basis:
            p.append(f"10.37(a)(2)(i) no basis: {a.text[:50]}")
    for f in m.facts:
        if not f.source:
            p.append(f"10.37(a)(2)(iii) no source: {f.id}")
        if f.contradicted_by:
            p.append(f"10.37(a)(3) relied on despite "
                     f"{f.contradicted_by}: {f.id}")
    ids = {f.id for f in m.facts}
    for a in m.authorities:
        if not a.verified_by:
            p.append(f"10.22 citation not verified: {a.cite}")
        if not set(a.applied_to) & ids:
            p.append(f"10.37(a)(2)(v) not related to facts: {a.cite}")
    for r in m.reliance:
        if r.kind == "model" and not r.verified_by:
            p.append(f"10.22(b) no presumption for a model: {r.on}")
    if LOTTERY.search(m.body):
        p.append("10.37(a)(2)(vi) audit chance considered")
    return p
