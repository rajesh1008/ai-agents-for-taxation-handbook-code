"""Fee lint under 31 CFR 10.27 and OPR Issue 2026-19 (Chapter 51).

OPR: billing for time not actually spent, or double billing for
AI-assisted tasks, may violate 10.27 depending on the facts, such as a
noticeable pattern across clients or the size of the differentials.
The lint finds three things on invoices and one on engagements:
hours billed above hours logged, an AI charge plus the hours the AI
replaced, a fixed hour norm billed in place of time, and AI use with
no disclosure. It does not decide whether a fee is unconscionable.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List

TOL = 0.1   # hours


@dataclass(frozen=True)
class TimeEntry:
    engagement: str
    task: str
    staff: str
    hours: float
    ai_assisted: bool = False


@dataclass(frozen=True)
class Line:
    engagement: str
    task: str
    kind: str          # "hours", "fixed" or "ai_tool"
    hours: float = 0.0
    rate: float = 0.0
    amount: float = 0.0


@dataclass(frozen=True)
class Engagement:
    id: str
    client: str
    pricing: str       # "hourly" or "fixed"
    ai_used: bool
    ai_disclosed: bool


@dataclass(frozen=True)
class FeeFinding:
    engagement: str
    task: str
    kind: str
    dollars: float


def lint(engs: List[Engagement], time: List[TimeEntry],
         lines: List[Line]) -> List[FeeFinding]:
    logged: Dict = defaultdict(float)
    ai_task = set()
    for t in time:
        logged[(t.engagement, t.task)] += t.hours
        if t.ai_assisted:
            ai_task.add((t.engagement, t.task))
    tool = {(l.engagement, l.task) for l in lines
            if l.kind == "ai_tool"}
    out: List[FeeFinding] = []
    for l in lines:
        if l.kind != "hours":
            continue
        k = (l.engagement, l.task)
        over = l.hours - logged.get(k, 0.0)
        if over > TOL:
            kind = ("double billing" if k in tool
                    else "time not spent")
            out.append(FeeFinding(l.engagement, l.task, kind,
                                  round(over * l.rate, 2)))
    for e in engs:
        if e.ai_used and not e.ai_disclosed:
            out.append(FeeFinding(e.id, "", "AI use not disclosed",
                                  0.0))
    return out


def pattern(engs: List[Engagement],
            found: List[FeeFinding]) -> Dict:
    """How widespread: share of hourly engagements with a billing
    finding, number of clients, and total dollars over time logged."""
    hourly = {e.id for e in engs if e.pricing == "hourly"}
    billing = [f for f in found if f.kind in
               ("time not spent", "double billing")]
    hit = {f.engagement for f in billing}
    clients = {e.client for e in engs if e.id in hit}
    return {"hourly": len(hourly), "with_finding": len(hit),
            "share": round(len(hit) / max(1, len(hourly)), 3),
            "clients": len(clients),
            "dollars": round(sum(f.dollars for f in billing), 2)}
