"""Northbridge's 2023 examination, June 2027 (synthetic facts; real procedure).

Chapter 13 opened the exam (research credit, Form 1120 for 2023, filed 10 October 2024).
On 1 June 2027 the examiner issued a Form 5701 (Notice of Proposed Adjustment) disallowing
the credit for five of fourteen business components. Two clocks matter: the response date
agreed with the examiner, and the assessment statute (IRC 6501(a): three years from filing).
Appeals will not accept a non-docketed proposed deficiency case with fewer than 365 days
left on the ASED (IRM 8.21.3.2.1), so a taxpayer who wants Appeals must decide on a Form 872
consent. That decision is a person's; the tracker only computes the days.

Run from code/:  python -m chapters.ch30_controversy.northbridge_exam
"""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Dict, List

from levy.core.money import D

FILED = date(2024, 10, 10)
ASED = date(2027, 10, 10)
NOPA_DATE = date(2027, 6, 1)
NOPA_RESPONSE_AGREED = date(2027, 7, 1)
APPEALS_MIN_DAYS = 365
CREDIT_CLAIMED = D(118000)          # Chapter 13
CREDIT_PROPOSED_DISALLOWED = D(38600)

ELEMENTS = ("permitted purpose", "technological in nature",
            "elimination of uncertainty", "process of experimentation")   # IRC 41(d)(1)


@dataclass
class Evidence:
    bates: str
    doc: str
    element: str
    quote: str


@dataclass
class Component:
    code: str
    name: str
    credit: Decimal
    evidence: List[Evidence] = field(default_factory=list)

    def gaps(self) -> List[str]:
        have = {e.element for e in self.evidence}
        return [x for x in ELEMENTS if x not in have]


def components() -> List[Component]:
    def ev(b, doc, el, q):
        return Evidence(b, doc, el, q)
    return [
        Component("BC-03", "Sealed bearing housing, rev C", D(9200), [
            ev("NB-001204", "Design brief 2023-02", "permitted purpose",
               "reduce housing weight by 18% while holding IP67"),
            ev("NB-001219", "FEA report", "technological in nature",
               "finite element analysis of wall thickness under thermal load"),
            ev("NB-001240", "Design review minutes", "elimination of uncertainty",
               "unknown whether a 2.1 mm wall would hold the seal at 90 C"),
            ev("NB-001266", "Test log T-114 to T-131", "process of experimentation",
               "three wall profiles tested to failure; profile B selected")]),
        Component("BC-05", "Gearbox noise reduction", D(8100), [
            ev("NB-002010", "Customer specification", "permitted purpose",
               "reduce gear whine below 62 dB at 1,800 rpm"),
            ev("NB-002031", "Acoustic test plan", "technological in nature",
               "modal analysis and helix-angle variants")]),
        Component("BC-07", "Controller firmware port", D(7400), [
            ev("NB-003100", "Project charter", "permitted purpose",
               "port controller firmware to the new MCU")]),
        Component("BC-09", "Coating adhesion trial", D(6900), [
            ev("NB-004002", "Trial request", "permitted purpose",
               "improve coating adhesion on recycled aluminium"),
            ev("NB-004020", "Lab notebook p. 14-31", "elimination of uncertainty",
               "adhesion on recycled alloy not predictable from supplier data"),
            ev("NB-004051", "Lab notebook p. 32-58", "process of experimentation",
               "five surface treatments, two cure cycles, pull tests recorded"),
            ev("NB-004090", "Metallurgy memo", "technological in nature",
               "surface energy measured by contact angle on each alloy batch")]),
        Component("BC-12", "Packaging line jig", D(7000), [
            ev("NB-005001", "Purchase order", "permitted purpose",
               "jig to hold housings on the packaging line")]),
    ]


def days_left(today: date) -> int:
    return (ASED - today).days


def appeals_needs_consent(today: date, appeals_receipt: date) -> bool:
    return (ASED - appeals_receipt).days < APPEALS_MIN_DAYS


def run(verbose=True):
    today = date(2027, 6, 14)
    cs = components()
    out = {"days_to_ased": days_left(today),
           "appeals_needs_872": appeals_needs_consent(today, date(2027, 8, 15)),
           "gaps": {c.code: c.gaps() for c in cs},
           "credit_at_issue": sum((c.credit for c in cs), D(0))}
    if verbose:
        for k, v in out.items():
            print(k, v)
    return out


if __name__ == "__main__":
    run()
