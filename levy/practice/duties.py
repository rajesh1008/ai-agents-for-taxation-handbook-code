"""Duty map: rule -> control -> evidence (Chapter 51).

A duty is a sentence from a rule. A control is something the firm does
or runs that discharges it, named by the code path or procedure that
implements it. Evidence is an artifact that shows the control ran,
with the date it was last produced and how old it may get. check()
lists four kinds of gap: a duty with no control, a control whose code
path does not exist, a control with no evidence, and stale evidence.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional


@dataclass(frozen=True)
class Duty:
    id: str
    source: str          # e.g. "31 CFR 10.22(a)"
    text: str


@dataclass(frozen=True)
class Control:
    id: str
    duties: tuple        # duty ids it discharges
    what: str
    path: Optional[str] = None   # code path, relative to code/
    owner: str = ""


@dataclass(frozen=True)
class Evidence:
    control: str
    artifact: str
    produced: Optional[date]
    max_age_days: int


@dataclass
class Gap:
    kind: str
    ref: str
    note: str


def check(duties: List[Duty], controls: List[Control],
          evidence: List[Evidence], today: date,
          root: Path) -> List[Gap]:
    gaps: List[Gap] = []
    covered = {d for c in controls for d in c.duties}
    for d in duties:
        if d.id not in covered:
            gaps.append(Gap("no control", d.id, d.source))
    known = {d.id for d in duties}
    by_control: Dict[str, List[Evidence]] = {}
    for e in evidence:
        by_control.setdefault(e.control, []).append(e)
    for c in controls:
        for d in c.duties:
            if d not in known:
                gaps.append(Gap("unknown duty", c.id, d))
        if c.path and not (root / c.path).exists():
            gaps.append(Gap("missing code", c.id, c.path))
        evs = by_control.get(c.id, [])
        if not evs:
            gaps.append(Gap("no evidence", c.id, c.what))
        for e in evs:
            if e.produced is None:
                gaps.append(Gap("never produced", c.id, e.artifact))
            elif (today - e.produced).days > e.max_age_days:
                age = (today - e.produced).days
                gaps.append(Gap("stale", c.id,
                                f"{e.artifact} ({age} days)"))
    return gaps


def coverage(duties: List[Duty], controls: List[Control],
             evidence: List[Evidence], today: date,
             root: Path) -> Dict[str, str]:
    """Per duty: 'evidenced', 'control only' or 'none'."""
    bad = {g.ref for g in check(duties, controls, evidence, today, root)
           if g.kind in ("missing code", "no evidence",
                         "never produced", "stale")}
    out = {}
    for d in duties:
        cs = [c for c in controls if d.id in c.duties]
        if not cs:
            out[d.id] = "none"
        elif any(c.id not in bad for c in cs):
            out[d.id] = "evidenced"
        else:
            out[d.id] = "control only"
    return out
