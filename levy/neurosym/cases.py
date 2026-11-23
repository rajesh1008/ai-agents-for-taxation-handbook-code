"""Narrative tax cases with answers from the 2025 federal rule pack.

The narratives are generated from templates with varied wording, names and
amounts, so they are easier than real client letters. The answer for each is
line 16 of Form 1040 computed by levy.rules, whose 2025 pack matches the
Carters' signed return and 408 hand-checked fields (Chapter 18).
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List

from levy.core.money import D
from levy.rules.factgraph import Graph
from levy.rules.pack import get_pack
import levy.rules.packs  # noqa: F401  (registers packs)

FIRST = ["Asha", "Ben", "Carmen", "Dev", "Elena", "Farid", "Grace", "Hugo",
         "Ines", "Jonah", "Keiko", "Luis", "Mira", "Noel", "Olga", "Priya"]
EMPLOYERS = ["Kestrel Foods", "Northgate Clinic", "Bluefin Logistics",
             "Harbor Schools", "Marlow Insurance", "Tallis Engineering"]

# The facts the parser must produce. Everything else is fixed at zero/False.
SCHEMA = {
    "filing_status": "one of single, mfj, mfs, hoh, qss",
    "wages": "total wages from all W-2s, in dollars",
    "taxable_interest": "taxable interest, in dollars",
    "ordinary_dividends": "ordinary dividends, in dollars",
    "qualified_dividends": "qualified dividends, in dollars",
    "age65_or_blind_boxes": "number of taxpayers (0-2) aged 65 or over at year end, plus number blind",
    "can_be_claimed_as_dependent": "true if someone else can claim the taxpayer as a dependent",
}


@dataclass
class Case:
    id: str
    text: str
    facts: Dict
    answer: Decimal
    question: str = "What is the income tax on Form 1040 line 16 for 2025?"


def to_graph_facts(f: Dict) -> Dict:
    wages = D(f["wages"])
    return {
        "/filingStatus": f["filing_status"], "/w2Box1Total": wages,
        "/otherWages": D(0), "/taxableInterest": D(f["taxable_interest"]),
        "/qualifiedDividends": D(f["qualified_dividends"]),
        "/ordinaryDividends": D(f["ordinary_dividends"]),
        "/retirementIncome": D(0), "/capitalGain": D(0), "/qdcgNetGain": D(0),
        "/schedule1Income": D(0), "/adjustments": D(0),
        "/canBeClaimedAsDependent": bool(f["can_be_claimed_as_dependent"]),
        "/spouseItemizesSeparately": False, "/dualStatusAlien": False,
        "/agedBlindBoxes": int(f["age65_or_blind_boxes"]),
        "/earnedIncome": wages, "/electsToItemize": False,
        "/itemizedDeductions": D(0), "/qbiDeduction": D(0), "/schedule1A": D(0),
    }


def solve(facts: Dict, year: int = 2025) -> Decimal:
    g = Graph(get_pack("us", year).build(), to_graph_facts(facts))
    r = g.get("/line16")
    if not r.complete:
        raise ValueError("incomplete")
    return r.value


def _money(x):
    return f"${x:,}"


def make_cases(n: int = 24, seed: int = 19) -> List[Case]:
    rnd = random.Random(seed)
    out = []
    kinds = ["single", "mfj", "hoh", "mfs", "single_old", "mfj_old",
             "dependent", "single_div"]
    for i in range(n):
        kind = kinds[i % len(kinds)]
        a, b = rnd.sample(FIRST, 2)
        e1, e2 = rnd.sample(EMPLOYERS, 2)
        w1 = rnd.randrange(18000, 140000, 50)
        w2 = rnd.randrange(9000, 90000, 50) if kind.startswith("mfj") else 0
        interest = rnd.choice([0, 0, rnd.randrange(40, 2400)])
        div = rnd.randrange(300, 6000) if kind == "single_div" else rnd.choice([0, 0, rnd.randrange(50, 900)])
        qd = (div * rnd.choice([1, 0.8, 0.6]) // 1) if div else 0
        qd = int(qd)
        status = {"single": "single", "single_old": "single", "single_div": "single",
                  "dependent": "single", "mfj": "mfj", "mfj_old": "mfj",
                  "hoh": "hoh", "mfs": "mfs"}[kind]
        boxes = {"single_old": 1, "mfj_old": rnd.choice([1, 2])}.get(kind, 0)
        dep = kind == "dependent"
        if dep:
            w1 = rnd.randrange(800, 14000, 50)
        s = []
        if status == "mfj":
            s.append(f"{a} and {b} are married and file a joint return for 2025.")
            s.append(f"{a} earned {_money(w1)} in wages from {e1}, shown on a W-2, and {b} earned {_money(w2)} from {e2}.")
        elif status == "mfs":
            s.append(f"{a} is married to {b} but they file separate returns for 2025; {b} takes the standard deduction too.")
            s.append(f"{a}'s W-2 from {e1} shows wages of {_money(w1)}.")
        elif status == "hoh":
            s.append(f"{a} is unmarried and qualifies as head of household for 2025, paying the costs of a home for a daughter.")
            s.append(f"{a} earned {_money(w1)} in wages at {e1}.")
        else:
            s.append(f"{a} is single for 2025.")
            s.append(f"{a} received a W-2 from {e1} reporting {_money(w1)} of wages.")
        if dep:
            s.append(f"{a} is 19 and a full-time student, and {a}'s parents claim {a} as a dependent on their return.")
        if kind == "single_old":
            s.append(f"{a} turned 66 in 2025.")
        if kind == "mfj_old":
            s.append(f"{a} was 67 at the end of 2025" + (f" and {b} was 65." if boxes == 2 else f"; {b} was 61."))
        if interest:
            s.append(f"A savings account paid {_money(interest)} of taxable interest.")
        if div:
            s.append(f"A brokerage Form 1099-DIV shows ordinary dividends of {_money(div)}, of which {_money(qd)} are qualified dividends.")
        s.append("There is no other income, no adjustments, and the standard deduction is used.")
        facts = dict(filing_status=status, wages=w1 + w2, taxable_interest=interest,
                     ordinary_dividends=div, qualified_dividends=qd,
                     age65_or_blind_boxes=boxes, can_be_claimed_as_dependent=dep)
        out.append(Case(f"N{i+1:02d}", " ".join(s), facts, solve(facts)))
    return out
