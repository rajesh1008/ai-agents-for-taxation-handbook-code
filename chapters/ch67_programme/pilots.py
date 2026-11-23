"""Halvorsen's twelve pilot candidates, scored with Chapter 5's method.

Scores (1-5) are Grace's workshop judgements after discovery week,
illustrative. Two fields are new in this chapter:
  units_90d  how many checkable units the pilot would see in its first
             ninety days (invoices, deductee rows, returns...)
  blockers   discovery items (discovery.PLANTED) that must be resolved
             before the pilot can touch real work, with the months each
             takes to resolve (illustrative)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from chapters.ch05_work_map.score import Opportunity

# months to resolve each blocking discovery item (illustrative)
RESOLVE_MONTHS = {"K02": 6, "K04": 3}


@dataclass(frozen=True)
class Candidate:
    op: Opportunity
    units_90d: int
    blockers: tuple = ()

    @property
    def months_to_start(self) -> int:
        return max([RESOLVE_MONTHS[b] for b in self.blockers], default=0)


def _c(i, name, layer, v, e, ec, d, j, dr, r, units, blockers=()):
    return Candidate(Opportunity(i, "enterprise", layer, name, v, e, ec, d,
                                 j, dr, r), units, tuple(blockers))


CANDIDATES = [
    _c("P01", "Intercompany tie, three entities", "preparation",
       3, 4, 4, 5, 2, 3, 2, 150),
    _c("P02", "India TDS statements and deposits", "preparation",
       4, 4, 4, 4, 2, 4, 3, 1900),
    _c("P03", "India GST input credit reconciliation", "preparation",
       4, 3, 3, 5, 2, 4, 2, 1200),
    _c("P04", "Group filing calendar and register", "preparation",
       2, 3, 5, 4, 2, 3, 2, 300),
    _c("P05", "US exemption certificate validation", "preparation",
       3, 3, 3, 4, 2, 3, 2, 200),
    _c("P06", "Provision rate reconciliation tie-out", "preparation",
       2, 4, 5, 4, 3, 3, 4, 1, ["K04"]),
    _c("P07", "Treaty research memos", "advice",
       1, 4, 4, 1, 5, 3, 4, 6),
    _c("P08", "Notice triage, three countries", "representation",
       2, 2, 4, 4, 3, 4, 3, 25),
    _c("P09", "German VAT return review", "preparation",
       4, 3, 3, 4, 2, 3, 3, 9, ["K02"]),
    _c("P10", "Transfer-pricing margin monitoring", "advice",
       2, 3, 5, 3, 4, 3, 3, 1),
    _c("P11", "US payroll tax reconciliation", "preparation",
       2, 3, 3, 5, 1, 4, 2, 13),
    _c("P12", "Employee expense review", "preparation",
       5, 2, 2, 3, 3, 3, 4, 3000, ["K02"]),
]


def eligible(c: Candidate, min_units=100, max_months=0) -> Dict[str, bool]:
    """Chapter 67's first-pilot rules, each as a named test."""
    return {"do_first": _quadrant(c.op) == "do first",
            "checkable": c.op.determinism >= 4,
            "enough_units": c.units_90d >= min_units,
            "unblocked": c.months_to_start <= max_months,
            "not_advice": c.op.layer in ("preparation", "support")}


def _quadrant(o):
    from chapters.ch05_work_map.score import quadrant
    return quadrant(o)
