"""The organiser as a fact checklist.

A paper organiser asks every client every question. Levy's organiser is a list
of items, each with the fact or document it collects, why the return needs it,
and a rule saying which clients it applies to. The filing-status questions are
a small fact graph (Chapter 18), so a question is asked only while its answer
could still change the result.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List

from levy.rules.factgraph import All, Cmp, Const, Dep, FactDictionary, Graph, If, Not

TAX_YEAR = 2026


@dataclass(frozen=True)
class Profile:
    """What the firm already knows about a household before intake starts."""
    client_id: str
    prior_year_forms: tuple = ()        # e.g. ("W-2", "1099-R")
    told_us: tuple = ()                 # changes the client reported, e.g. ("new rental",)
    spouse_died_year: int = 0
    has_rental: bool = False
    has_business: bool = False


@dataclass(frozen=True)
class Item:
    key: str
    kind: str                            # "fact" or "document"
    question: str                        # plain words, one fact
    why: str                             # what on the return needs it
    applies: Callable[[Profile], bool] = lambda p: True
    priority: int = 2                    # 1 blocks preparation outright


ORGANISER: List[Item] = [
    Item("contact.confirmed", "fact", "Is your address and phone number still the same as last year?",
         "Return header and our contact record", priority=2),
    Item("doc.w2", "document", "Please upload each W-2 you received for 2026.",
         "Wages, Form 1040 line 1a", lambda p: "W-2" in p.prior_year_forms, 1),
    Item("doc.1099r", "document", "Please upload the 1099-R for your pension.",
         "Pensions, Form 1040 lines 5a and 5b", lambda p: "1099-R" in p.prior_year_forms, 1),
    Item("fact.ssa_benefits", "fact", "Did you receive Social Security benefits in 2026?",
         "Social Security benefits, Form 1040 lines 6a and 6b",
         lambda p: p.spouse_died_year > 0 or "SSA-1099" in p.prior_year_forms, 1),
    Item("doc.ssa1099", "document", "Please upload the SSA-1099 statement from Social Security.",
         "Form 1040 line 6a", lambda p: "SSA-1099" in p.prior_year_forms, 1),
    Item("doc.property_tax", "document", "Please upload the 2026 property tax statement for the rental.",
         "Schedule E taxes", lambda p: p.has_rental, 1),
    Item("fact.rental_days", "fact", "How many days in 2026 was the rental let to tenants?",
         "Schedule E fair rental days", lambda p: p.has_rental, 1),
    Item("fact.rental_personal_days", "fact", "Did you or your family use the rental yourselves at any point in 2026?",
         "Schedule E personal use days", lambda p: p.has_rental, 2),
    Item("doc.bank_dec", "document", "Please upload the December 2026 business bank statement.",
         "Year-end reconciliation", lambda p: p.has_business, 1),
    Item("fact.new_assets", "fact", "Did the business buy any equipment costing more than $2,500 in 2026?",
         "Depreciation, Form 4562", lambda p: p.has_business, 2),
    Item("fact.estimated_payments", "fact", "Did you make any estimated tax payments for 2026?",
         "Payments, Form 1040 line 26", priority=1),
    Item("fact.accounts_closed", "fact", "Did you close or open any bank or brokerage accounts in 2026?",
         "Expected 1099 list", priority=2),
    Item("fact.ip_pin", "fact", "Did the IRS send you an Identity Protection PIN for 2027?",
         "Needed to e-file if issued", priority=2),
]


def checklist(p: Profile) -> List[Item]:
    return [i for i in ORGANISER if i.applies(p)]


def filing_status_dictionary() -> FactDictionary:
    """Filing status for 2026 as a fact graph (IRC section 2; Publication 501).

    Married at year end: joint or separate (a preference question for later).
    Spouse died in 2026: joint is still available for the year of death.
    Spouse died in 2024 or 2025, not remarried, with a dependent child living
    at home all year and more than half the home's cost paid: qualifying
    surviving spouse. Otherwise head of household if a qualifying person and
    more than half the home's cost; otherwise single.
    """
    d = FactDictionary("filing-status-2026")
    d.writable("married_dec31", "bool", "Marital status on 31 December")
    d.writable("spouse_died_year", "int", "Year of spouse's death, 0 if none")
    d.writable("remarried", "bool", "Remarried before year end")
    d.writable("dependent_child_home", "bool", "Dependent child lived at home all year")
    d.writable("paid_half_home", "bool", "Paid more than half the cost of keeping up the home")
    d.writable("qualifying_person", "bool", "Has a qualifying person for head of household")
    died_recently = All([Cmp(Dep("spouse_died_year"), ">=", Const(TAX_YEAR - 2)),
                         Cmp(Dep("spouse_died_year"), "<=", Const(TAX_YEAR - 1))])
    qss = All([died_recently, Not(Dep("remarried")), Dep("dependent_child_home"), Dep("paid_half_home")])
    hoh = All([Dep("qualifying_person"), Dep("paid_half_home")])
    d.derived("status", "text",
              If(Dep("married_dec31"), Const("married: joint or separate"),
                 If(Cmp(Dep("spouse_died_year"), "==", Const(TAX_YEAR)), Const("married: joint (year of death)"),
                    If(qss, Const("qualifying surviving spouse"),
                       If(hoh, Const("head of household"), Const("single"))))),
              "IRC section 2; Publication 501")
    return d


FS_QUESTIONS: Dict[str, str] = {
    "married_dec31": "Were you married on 31 December 2026?",
    "spouse_died_year": "In which year did your spouse die?",
    "remarried": "Had you remarried by 31 December 2026?",
    "dependent_child_home": "Did a child you could claim as a dependent live with you for all of 2026?",
    "qualifying_person": "Did a relative you support live with you for more than half of 2026?",
    "paid_half_home": "Did you pay more than half the cost of keeping up your home in 2026?",
}


@dataclass
class Intake:
    """Organiser answers and the filing-status graph for one client."""
    profile: Profile
    answers: Dict[str, object] = field(default_factory=dict)      # organiser key -> value or "received"
    graph: Graph = None

    def __post_init__(self):
        if self.graph is None:
            self.graph = Graph(filing_status_dictionary())

    def open_items(self) -> List[Item]:
        return [i for i in checklist(self.profile) if i.key not in self.answers]

    def status_questions(self) -> List[str]:
        """Writable facts that could still change the filing status, in asking order."""
        order = list(FS_QUESTIONS)
        return sorted(self.graph.missing("status"), key=order.index)

    def next_question(self):
        """One question at a time: blocking organiser items first, then filing status,
        then the rest. Returns (key, text) or None when nothing is left to ask."""
        items = self.open_items()
        for i in sorted(items, key=lambda i: i.priority):
            if i.priority == 1:
                return i.key, i.question
        fs = [k for k in self.status_questions() if k not in self.answers]   # asked, unresolved: a person's
        if fs:
            return fs[0], FS_QUESTIONS[fs[0]]
        if items:
            return items[0].key, items[0].question
        return None
