"""Scope: what a rule pack covers, and a refusal for everything else.

A pack that computes a partial return as if it were whole is wrong in a way
no test of its rules will find. Scope is written down as data: the documents
and lines a pack supports, and the reasons it refuses a household.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, List, Set


@dataclass(frozen=True)
class Scope:
    pack: str
    documents: Set[str]                 # source documents the pack can use
    lines: Set[str]                     # derived facts it may report
    refuse_documents: Set[str] = field(default_factory=set)  # named gaps
    note: str = ""


@dataclass
class ScopeReport:
    pack: str
    in_scope: bool
    reasons: List[str]

    def __str__(self):
        head = "in scope" if self.in_scope else "OUT OF SCOPE"
        return f"{self.pack}: {head}" + "".join(f"\n  - {r}" for r in self.reasons)


def check(scope: Scope, documents: Iterable[str],
          requested: Iterable[str] = ()) -> ScopeReport:
    reasons: List[str] = []
    for doc in sorted(set(documents)):
        if doc in scope.refuse_documents:
            reasons.append(f"{doc}: known gap; this pack has no rules for it")
        elif doc not in scope.documents:
            reasons.append(f"{doc}: not a document this pack was built for")
    for line in sorted(set(requested)):
        if line not in scope.lines:
            reasons.append(f"{line}: outside the lines this pack computes")
    return ScopeReport(scope.pack, not reasons, reasons)


US_FEDERAL_1040_TO_16 = Scope(
    pack="us federal, Form 1040 lines 1a-16",
    documents={"W-2", "1099-INT", "1099-DIV", "1099-R", "1099-B summary",
               "SSA-1099 taxable amount", "Schedule 1 total",
               "itemized deductions total", "QBI deduction amount"},
    lines={"/line1a", "/line1z", "/line9", "/line11a", "/standardDeduction",
           "/line12e", "/line14", "/line15", "/line16"},
    refuse_documents={"Schedule C detail", "Schedule K-1 detail",
                      "Form 1116", "Form 6251", "Form 8615", "Form 2555",
                      "Form 8960"},
    note="Totals from other schedules are writable facts prepared elsewhere.",
)
