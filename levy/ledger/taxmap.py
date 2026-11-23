"""Map chart-of-accounts codes to tax-return lines (Chapter 6).

A mapping is data with provenance: who or what proposed it, who approved it,
and on what authority. Levy refuses to produce tax-line totals while any
account with a balance is unmapped or unapproved. A model may *propose*
mappings; only a named human can *approve* them.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

from levy.core.money import ZERO, whole_dollars
from .model import AccountType, Ledger

# Form 1120-S (2025), page 1, lines 1a-22 and the Schedule K items Lakeview uses.
F1120S_LINES = {
    "1a": "Gross receipts or sales",
    "1b": "Returns and allowances",
    "2": "Cost of goods sold (Form 1125-A)",
    "5": "Other income (loss)",
    "7": "Compensation of officers",
    "8": "Salaries and wages",
    "9": "Repairs and maintenance",
    "10": "Bad debts",
    "11": "Rents",
    "12": "Taxes and licenses",
    "13": "Interest",
    "14": "Depreciation (Form 4562)",
    "16": "Advertising",
    "17": "Pension, profit-sharing, etc., plans",
    "18": "Employee benefit programs",
    "20": "Other deductions (statement)",
    "K4": "Schedule K line 4, interest income",
    "K11": "Schedule K line 11, section 179 deduction",
    "K12a": "Schedule K line 12a, charitable contributions",
    "K16c": "Schedule K line 16c, nondeductible expenses",
    "K16d": "Schedule K line 16d, distributions",
    "BS": "Balance sheet only (Schedule L)",
}

DEDUCTION_LINES = ["7", "8", "9", "10", "11", "12", "13", "14", "16", "17", "18", "20"]


@dataclass(frozen=True)
class Mapping:
    account: str
    line: str
    proposed_by: str                # "rule", "model:<id>", or a person
    approved_by: Optional[str] = None
    approved_on: Optional[date] = None
    note: str = ""


class MappingError(Exception):
    pass


def load_mappings(path: Path) -> Dict[str, Mapping]:
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["line"] not in F1120S_LINES:
                raise MappingError(f"{r['account']}: unknown tax line {r['line']}")
            out[r["account"]] = Mapping(
                r["account"], r["line"], r["proposed_by"],
                r.get("approved_by") or None,
                date.fromisoformat(r["approved_on"]) if r.get("approved_on") else None,
                r.get("note", ""))
    return out


def gaps(led: Ledger, maps: Dict[str, Mapping], start: date, end: date) -> List[str]:
    """Accounts with activity that are unmapped or unapproved. Must be empty to proceed."""
    problems = []
    for code, a in sorted(led.accounts.items()):
        active = led.balance(code, start, end) != 0 or (
            a.type in (AccountType.ASSET, AccountType.LIABILITY, AccountType.EQUITY)
            and led.balance(code, end=end) != 0)
        if not active:
            continue
        m = maps.get(code)
        if m is None:
            problems.append(f"{code} {a.name}: unmapped")
        elif not m.approved_by:
            problems.append(f"{code} {a.name}: proposed by {m.proposed_by}, not approved")
    return problems


def tax_lines(led: Ledger, maps: Dict[str, Mapping], start: date, end: date,
              adjustments: Optional[Dict[str, object]] = None) -> Dict[str, object]:
    """Sum P&L accounts onto 1120-S lines, apply book-to-tax adjustments, round per line."""
    g = gaps(led, maps, start, end)
    if g:
        raise MappingError("cannot map: " + "; ".join(g))
    raw: Dict[str, object] = {}
    for code, a in led.accounts.items():
        if a.type not in (AccountType.INCOME, AccountType.EXPENSE):
            continue
        amt = led.balance(code, start, end)
        if amt == 0:
            continue
        line = maps[code].line
        if line == "BS":
            raise MappingError(f"{code}: P&L account mapped to balance sheet")
        # contra-income (returns) is carried as a positive amount on 1b
        raw[line] = raw.get(line, ZERO) + (-amt if line == "1b" else amt)
    for line, amt in (adjustments or {}).items():
        raw[line] = raw.get(line, ZERO) + amt
    lines = {k: whole_dollars(v) for k, v in raw.items()}   # round each line first
    lines["1c"] = lines.get("1a", ZERO) - lines.get("1b", ZERO)
    lines["3"] = lines["1c"] - lines.get("2", ZERO)
    lines["6"] = lines["3"] + lines.get("4", ZERO) + lines.get("5", ZERO)
    lines["21"] = sum((lines.get(k, ZERO) for k in DEDUCTION_LINES), ZERO)
    lines["22"] = lines["6"] - lines["21"]
    return dict(sorted(lines.items(), key=lambda kv: _order(kv[0])))


def _order(k: str):
    import re
    m = re.match(r"([A-Z]*)(\d+)([a-z]*)", k)
    return (m.group(1), int(m.group(2)), m.group(3)) if m else ("Z", 0, k)
