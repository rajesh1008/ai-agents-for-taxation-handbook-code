"""Transfer-pricing comparables: quantitative screens, Rule 81 weighted
PLIs and the decision trail.

India, Income-tax Rules 2026, rule 81 (made under s.165 of the
Income-tax Act, 2025; text in chapters/ch28_corporate_agents/sources/):
where a comparable's data for more than one year is used, its PLI in
the dataset is the weighted average (TNMM: weight by the base, here
operating cost), i.e. total OP / total OE over the years used; with
six or more entries the range is the 35th to 65th percentile and a
price outside it is adjusted to the median (levy.corporate.tp).
The screens below are the benchmark's documented search strategy,
fixed before the search; they are a firm's choices, not law.
A functional accept or reject is a person's decision; a model may
propose one with a verbatim evidence quote, which is checked.
"""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from ..core.money import D, ZERO

SCREENS = {
    "Q1": "Revenue in the latest year between Rs 10 crore and "
          "Rs 500 crore",
    "Q2": "Related-party transactions at most 25% of revenue",
    "Q3": "Data available for the latest year (FY 2025-26)",
    "Q4": "No operating loss in two or more of the three years",
}
REASONS = {
    "ACCEPT": "Functionally comparable: engineering or contract "
              "manufacturing services for customers",
    "R_PROD": "Sells its own branded products",
    "R_SW": "Material software product or licensing revenue",
    "R_IP": "Significant own R&D or intangibles exploited by it",
    "R_DIV": "Diversified across unrelated activities without usable "
             "segment data",
    "R_EXT": "Extraordinary event in the period affecting results",
}


@dataclass
class Candidate:
    cid: str
    name: str
    description: str
    revenue_cr: Decimal
    rpt_pct: Decimal
    years: Dict[str, Optional[Tuple[Decimal, Decimal]]]  # FY: (OE, OP)


def quant_screens(c: Candidate) -> Dict[str, bool]:
    yrs = [v for v in c.years.values() if v is not None]
    losses = sum(1 for oe, op in yrs if op < 0)
    return {"Q1": D(10) <= c.revenue_cr <= D(500),
            "Q2": c.rpt_pct <= D(25),
            "Q3": c.years.get("FY2025-26") is not None,
            "Q4": losses < 2}


def weighted_pli(years) -> Decimal:
    """Rule 81(5) for TNMM weighted by cost: total OP / total OE."""
    yrs = [v for v in years.values() if v is not None]
    oe = sum((D(a) for a, _ in yrs), ZERO)
    op = sum((D(b) for _, b in yrs), ZERO)
    return op / oe


def quote_ok(evidence: str, description: str) -> bool:
    norm = lambda s: " ".join(s.lower().replace("\u2019", "'").split())
    e = norm(evidence).strip(" .\"'")
    return len(e) >= 12 and e in norm(description)


@dataclass
class Decision:
    cid: str
    screens: Dict[str, bool]
    proposed: str = ""            # model's reason code, if any
    evidence: str = ""
    evidence_ok: bool = False
    decision: str = ""            # person's reason code
    decided_by: str = ""
    note: str = ""
    history: List[tuple] = field(default_factory=list)

    def decide(self, code: str, who: str, note: str = ""):
        if code not in REASONS:
            raise ValueError(code)
        if not who:
            raise ValueError("a decision needs a person")
        if code != self.proposed and not note:
            raise ValueError("overriding the proposal needs a note")
        self.history.append((self.decision, code, who, note))
        self.decision, self.decided_by, self.note = code, who, note
