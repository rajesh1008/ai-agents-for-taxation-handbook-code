"""Missed-opportunity scan (deterministic heuristics)."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List

from ..core.money import D, ZERO
from .diagnostics import Flag, Severity


@dataclass
class Opportunity:
    code: str
    message: str
    severity: Severity = Severity.INFO


def scan_opportunities(lines: Dict[str, Decimal],
                       facts: dict | None = None) -> List[Opportunity]:
    """Suggest review questions; never auto-claims a credit."""
    facts = facts or {}
    out: List[Opportunity] = []
    agi = lines.get("11 AGI", ZERO)
    care = lines.get("Sch 3 line 2 dependent care", ZERO)
    ctc = lines.get("19 CTC/ODC", ZERO)
    sch_a = lines.get("Sch A total", ZERO)
    std_hint = lines.get("12 deduction", ZERO)
    # Care credit at floor while expenses might remain
    if care > 0 and care == D(600) and facts.get("care_expenses", ZERO) > D(3000):
        out.append(Opportunity(
            "CARE_LIMIT",
            "Dependent care credit at the one-person expense limit; "
            "confirm no second qualifying person.",
            Severity.INFO))
    # Itemize vs standard near-miss
    if sch_a and std_hint and abs(sch_a - std_hint) < D(500) and sch_a < std_hint:
        out.append(Opportunity(
            "NEAR_ITEMIZE",
            "Schedule A is within 500 of the deduction taken; re-check charity and SALT.",
            Severity.WARN))
    # High AGI with zero CTC/ODC but dependents claimed in facts
    if ctc == 0 and facts.get("dependents"):
        out.append(Opportunity(
            "NO_CTC",
            "Dependents present but CTC/ODC is zero; confirm ages and phaseout.",
            Severity.WARN))
    # Estimates / withholding for next year when balance due is high
    if lines.get("37 amount you owe", ZERO) >= D(5000):
        out.append(Opportunity(
            "ESTIMATES",
            "Large balance due: discuss 2027 withholding or estimates with the client.",
            Severity.INFO))
    # 25C/25D reminder
    if lines.get("Sch 3 line 5b energy", ZERO) == 0 and facts.get("asks_energy"):
        out.append(Opportunity(
            "ENERGY_TERMINATED",
            "Client asked about energy credits; confirm FS-2025-05 termination for 2026 property.",
            Severity.INFO))
    return out
