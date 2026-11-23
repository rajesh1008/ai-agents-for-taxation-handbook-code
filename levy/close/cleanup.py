"""Cleanup engagements: diagnose before changing anything (Chapter 7).

`diagnose` reads a book register and bank statements and produces findings
with a dollar size and a tax consequence, so the plan can be ordered by risk.
Nothing here edits the books.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from typing import Dict, List

from levy.core.money import D, ZERO
from .recon import Txn, match


@dataclass
class Finding:
    code: str
    title: str
    amount: object
    count: int
    tax_effect: str
    items: tuple = ()


def diagnose(book: List[Dict], bank: List[Txn], months: List[str]) -> List[Finding]:
    """book rows: id, date, amount (signed, bank view), payee, account."""
    out: List[Finding] = []
    # 1. duplicates: same date, amount and payee more than once
    seen = defaultdict(list)
    for r in book:
        seen[(r["date"], r["amount"], r["payee"].lower())].append(r["id"])
    dups = [ids for ids in seen.values() if len(ids) > 1]
    if dups:
        amt = sum((abs(D(next(r["amount"] for r in book if r["id"] == ids[0]))) * (len(ids) - 1)
                   for ids in dups), ZERO)
        out.append(Finding("DUP", "Probable duplicate imports", amt, sum(len(i) - 1 for i in dups),
                           "overstates income or expenses", tuple(i for ids in dups for i in ids[1:])))
    # 2. uncategorised
    unc = [r for r in book if r["account"] in ("", "Uncategorized Income", "Uncategorized Expense",
                                                 "Ask My Accountant")]
    if unc:
        out.append(Finding("UNC", "Uncategorised transactions", sum((abs(D(r["amount"])) for r in unc), ZERO),
                           len(unc), "unknown: deductibility and income not determined",
                           tuple(r["id"] for r in unc)))
    # 3. forced reconciliation adjustments
    forced = [r for r in book if r["account"] == "Reconciliation Discrepancies"]
    if forced:
        out.append(Finding("FRC", "Forced reconciliation adjustments", sum((D(r["amount"]) for r in forced), ZERO),
                           len(forced), "hides missing or duplicated transactions",
                           tuple(r["id"] for r in forced)))
    # 4. owner money booked as income
    own = [r for r in book if r["account"].endswith("Sales") and
           any(w in r["payee"].lower() for w in ("transfer from", "owner", "personal"))]
    if own:
        out.append(Finding("OWN", "Owner transfers recorded as sales", sum((D(r["amount"]) for r in own), ZERO),
                           len(own), "overstates gross receipts and tax", tuple(r["id"] for r in own)))
    # 5. bank lines with no book entry, per month
    res = match(bank, [Txn(r["id"], date.fromisoformat(r["date"]), r["amount"], r["payee"]) for r in book])
    missing = res.unmatched_bank
    if missing:
        out.append(Finding("MIS", "Bank transactions missing from books",
                           sum((abs(t.amount) for t in missing), ZERO), len(missing),
                           "omitted income or deductions", tuple(t.id for t in missing)))
    # 6. unreconciled months
    out.append(Finding("UNR", "Months never reconciled", ZERO, len(months), "no assurance the books are complete",
                       tuple(months)))
    return sorted(out, key=lambda f: -abs(D(f.amount)))


def payee_rules(book: List[Dict]) -> Dict[str, str]:
    """Learn payee -> account from categorised history, keeping only unanimous payees.

    Rules learned from history repeat history, including its mistakes.
    """
    seen: Dict[str, set] = defaultdict(set)
    for r in book:
        if r["account"] and not r["account"].startswith("Uncategorized") \
                and r["account"] not in ("Reconciliation Discrepancies",):
            seen[r["payee"].lower()].add(r["account"])
    return {p: next(iter(a)) for p, a in seen.items() if len(a) == 1}


def apply_rules(book: List[Dict], rules: Dict[str, str]):
    """Return (proposals, still_unknown). Proposals are suggestions for review, not edits."""
    props, unknown = [], []
    for r in book:
        if r["account"].startswith("Uncategorized"):
            acct = rules.get(r["payee"].lower())
            (props if acct else unknown).append((r["id"], r["payee"], acct))
    return props, unknown
