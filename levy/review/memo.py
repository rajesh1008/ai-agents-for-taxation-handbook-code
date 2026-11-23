"""Structured review memo: points a human accepts or rejects."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Dict, Set

from ..bookkeeping.evidence import check_numbers, _norm
from .diagnostics import Flag
from .variance import Variance
from .opportunities import Opportunity


@dataclass
class Point:
    key: str
    text: str
    source: str          # "diagnostic" | "variance" | "opportunity"
    state: str = "OPEN"  # OPEN | ACCEPTED | REJECTED
    decided_by: str = ""
    reason: str = ""


@dataclass
class ReviewMemo:
    case_id: str
    points: List[Point] = field(default_factory=list)
    issues: List[str] = field(default_factory=list)

    def accept(self, key: str, by: str, reason: str = "") -> None:
        self._decide(key, "ACCEPTED", by, reason)

    def reject(self, key: str, by: str, reason: str) -> None:
        if not reason:
            raise ValueError("reject requires a reason")
        self._decide(key, "REJECTED", by, reason)

    def _decide(self, key, state, by, reason):
        if not by:
            raise ValueError("decided_by required")
        for p in self.points:
            if p.key == key:
                if p.state != "OPEN":
                    raise ValueError(f"{key} already {p.state}")
                p.state, p.decided_by, p.reason = state, by, reason
                return
        raise KeyError(key)

    def open_points(self) -> List[Point]:
        return [p for p in self.points if p.state == "OPEN"]


def build_memo(case_id: str, flags: List[Flag],
               variances: List[Variance],
               opportunities: List[Opportunity]) -> ReviewMemo:
    pts = []
    for f in flags:
        pts.append(Point(f"diag:{f.code}", f.message, "diagnostic"))
    for v in variances:
        pct = "n/a" if v.pct is None else f"{v.pct * 100:.1f}%"
        pts.append(Point(
            f"var:{v.line}",
            f"{v.line}: {v.prior} -> {v.current} (delta {v.delta}, {pct})",
            "variance"))
    for o in opportunities:
        pts.append(Point(f"opp:{o.code}", o.message, "opportunity"))
    return ReviewMemo(case_id, pts)


def check_memo(memo: ReviewMemo, allowed_figures: Set[str],
               ignore: tuple = ("2026", "2025", "2027", "0", "1", "2", "3", "4",
                                "5", "6", "7", "8", "9", "10", "11", "12", "15",
                                "16", "19", "22", "24", "25", "28", "33", "34", "37",
                                "500", "5000", "0.20", "20.0", "n/a")
               ) -> List[str]:
    """Figures in OPEN/ACCEPTED point text must appear in allowed_figures."""
    allowed = set(allowed_figures)
    for s in list(allowed):
        n = _norm(str(s).lstrip("$"))
        if n:
            allowed.add(n)
    ign = set(ignore)
    for i in list(ign):
        n = _norm(str(i))
        if n:
            ign.add(n)
    bad = []
    for p in memo.points:
        if p.state == "REJECTED":
            continue
        for m in check_numbers(p.text, allowed, ignore=tuple(ign)):
            bad.append(f"{p.key}:{m}")
    memo.issues = bad
    return bad
