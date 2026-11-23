"""Review flags: severity model and reasonableness diagnostics."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict
from decimal import Decimal

from ..core.money import D, ZERO


class Severity(str, Enum):
    INFO = "info"
    WARN = "warn"
    BLOCK = "block"


@dataclass
class Flag:
    code: str
    severity: Severity
    message: str
    line: str = ""
    amount: Decimal = ZERO


def diagnose(lines: Dict[str, Decimal],
             prior: Dict[str, Decimal] | None = None,
             explained: List[str] | None = None) -> List[Flag]:
    """Deterministic reasonableness flags for a TY2026 Form 1040 line map."""
    flags: List[Flag] = []
    agi = lines.get("11 AGI", ZERO)
    tax = lines.get("16 tax", ZERO)
    owe = lines.get("37 amount you owe", ZERO)
    refund = lines.get("34 overpaid", ZERO)
    wages = lines.get("1a wages", ZERO)
    # Balance due / refund size
    if owe >= D(5000):
        flags.append(Flag("BAL_DUE_HIGH", Severity.WARN,
                          f"Amount owed {owe} is at least 5,000",
                          "37 amount you owe", owe))
    if refund >= D(5000):
        flags.append(Flag("REFUND_HIGH", Severity.WARN,
                          f"Overpayment {refund} is at least 5,000",
                          "34 overpaid", refund))
    # Tax vs AGI rough band (not a substitute for the engine)
    if agi > 0 and tax > agi:
        flags.append(Flag("TAX_GT_AGI", Severity.BLOCK,
                          "Line 16 tax exceeds AGI", "16 tax", tax))
    # Withholding coverage
    wh = lines.get("25a W-2 withholding", ZERO)
    total_tax = lines.get("24 total tax", ZERO)
    if total_tax > 0 and wh == 0 and wages > 0:
        flags.append(Flag("NO_WITHHOLDING", Severity.WARN,
                          "Wages present but W-2 withholding is zero",
                          "25a W-2 withholding", wh))
    # Explanation coverage
    if explained is not None:
        for key in ("11 AGI", "16 tax", "37 amount you owe"):
            if key in lines and key not in explained:
                flags.append(Flag("EXPLAIN_MISSING", Severity.BLOCK,
                                  f"No explanation for {key}", key))
    # Energy credit should be zero for post-2025 property path
    energy = lines.get("Sch 3 line 5b energy", ZERO)
    if energy > 0:
        flags.append(Flag("ENERGY_PRESENT", Severity.WARN,
                          "Energy credit present; confirm pre-2026 property",
                          "Sch 3 line 5b energy", energy))
    return flags
