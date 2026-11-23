"""Reconciliation exceptions and proposals to resolve them.

The matcher (Chapter 7) leaves unmatched bank lines, unmatched book lines and
suggestions. Each becomes an Exception. Something proposes how to resolve it:
the deterministic rules below, a model, or a person. `validate` decides whether
a proposal may go to the approval queue. It never decides that a proposal is
right; it rules out the ones that cannot be.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional, Sequence, Tuple, Union

from levy.close.recon import Result, Txn
from levy.core.money import D, ZERO

CASH = "1000"
PLUGS = {"6999"}                    # Ask My Accountant, suspense and the like never resolve an exception
TIMING = {"deposit_in_transit", "outstanding_payment"}
KINDS = TIMING | {"bank_only", "returned_payment", "duplicate_book", "transposition", "unknown"}

Entry = Union[None, str, List[Tuple[str, str, str]]]      # None, "reverse <id>", or [(account, debit, credit)]


@dataclass
class Exception_:
    id: str
    side: str                       # bank | book | pair
    bank: Optional[Txn]
    book: Optional[Txn]
    context: Dict[str, object] = field(default_factory=dict)

    @property
    def cash_effect(self) -> Decimal:
        """What the books' cash must change by for this item to stop being an exception
        (zero for timing items, which clear on their own)."""
        if self.side == "bank":
            return self.bank.amount
        if self.side == "pair":
            return self.bank.amount - self.book.amount
        return ZERO

    def describe(self) -> str:
        parts = []
        if self.bank:
            parts.append(f"bank line {self.bank.id} {self.bank.date} {self.bank.amount} '{self.bank.text}'")
        if self.book:
            parts.append(f"book line {self.book.id} {self.book.date} {self.book.amount} '{self.book.text}'")
        return "; ".join(parts)


def build(res: Result, book_all: Sequence[Txn]) -> List[Exception_]:
    out = []
    paired_bank, paired_book = set(), set()
    for s in res.suggestions:
        b = next(t for t in res.unmatched_bank if t.id == s.bank[0])
        k = next(t for t in res.unmatched_book if t.id == s.book[0])
        out.append(Exception_(f"{b.id}+{k.id}", "pair", b, k, {"reason": s.reason}))
        paired_bank.add(b.id)
        paired_book.add(k.id)
    for b in res.unmatched_bank:
        if b.id not in paired_bank:
            out.append(Exception_(b.id, "bank", b, None))
    for k in res.unmatched_book:
        if k.id not in paired_book:
            twins = [t.id for t in book_all if t.id != k.id and t.amount == k.amount and t.date == k.date]
            out.append(Exception_(k.id, "book", None, k, {"same_amount_and_date_in_books": twins}))
    return out


def rule_propose(e: Exception_, statement_end: date) -> Dict[str, object]:
    """Deterministic first pass: what a careful bookkeeper's checklist says."""
    if e.side == "pair":
        diff = abs(e.cash_effect)
        if diff and (diff * 100) % 900 == 0:
            amt = f"{diff:.2f}"
            exp_acct = "5000"
            lines = ([(CASH, amt, "0"), (exp_acct, "0", amt)] if e.cash_effect > 0
                     else [(exp_acct, amt, "0"), (CASH, "0", amt)])
            return dict(kind="transposition", entry=lines, why="difference divisible by 9; check the invoice")
        return dict(kind="unknown", entry=None, why="amounts differ; a person compares the source")
    if e.side == "book":
        if e.context.get("same_amount_and_date_in_books"):
            return dict(kind="duplicate_book", entry=f"reverse {e.book.id}",
                        why="same amount and date as another book line that matched the bank")
        if (statement_end - e.book.date).days <= 10:
            kind = "deposit_in_transit" if e.book.amount > 0 else "outstanding_payment"
            return dict(kind=kind, entry=None, why="recorded near the statement date; should clear")
        return dict(kind="unknown", entry=None, why="old book item not on the statement")
    t = e.bank.text.upper()
    amt = f"{abs(e.bank.amount):.2f}"
    if "RETURNED ITEM" in t and "FEE" not in t:
        return dict(kind="returned_payment", entry=None, why="returned customer payment: a person decides")
    if "FEE" in t or "SERVICE" in t:
        return dict(kind="bank_only", entry=[("6145", amt, "0"), (CASH, "0", amt)], why="bank charge")
    if "INTEREST" in t and e.bank.amount > 0:
        return dict(kind="bank_only", entry=[(CASH, amt, "0"), ("4900", "0", amt)], why="interest earned")
    return dict(kind="unknown", entry=None, why="bank line not in books")


def validate(e: Exception_, p: Dict[str, object], accounts: Sequence[str], statement_end: date,
             locked_through: Optional[date] = None, proposal_date: Optional[date] = None) -> List[str]:
    problems = []
    kind, entry = p.get("kind"), p.get("entry")
    if kind not in KINDS:
        problems.append(f"unknown kind {kind}")
    if kind in TIMING:
        if e.side != "book":
            problems.append("only a book line can be a timing item")
        elif (statement_end - e.book.date).days > 10:
            problems.append("too old to be timing")
        if entry:
            problems.append("timing items clear on their own; no entry")
        return problems
    if kind == "unknown" or entry is None:
        return problems if entry is None else problems + ["unknown kind with an entry"]
    if isinstance(entry, str):
        m = re.fullmatch(r"reverse (\S+)", entry)
        if not m:
            problems.append("entry string must be 'reverse <book id>'")
        elif kind != "duplicate_book" or e.side != "book" or m.group(1) != e.book.id:
            problems.append("reversal only for this exception's own duplicate book line")
        elif not e.context.get("same_amount_and_date_in_books"):
            problems.append("no matching original: not a duplicate")
        return problems
    try:
        dr = sum(D(l[1]) for l in entry)
        cr = sum(D(l[2]) for l in entry)
    except Exception:
        return problems + ["entry lines must be (account, debit, credit)"]
    if dr != cr or dr == 0:
        problems.append(f"unbalanced: debits {dr} credits {cr}")
    for a, _, _ in entry:
        if a not in accounts:
            problems.append(f"unknown account {a}")
        if a in PLUGS:
            problems.append(f"plug account {a} does not resolve an exception")
    cash = sum(D(l[1]) - D(l[2]) for l in entry if l[0] == CASH)
    if cash != e.cash_effect:
        problems.append(f"cash changes by {cash}, the exception needs {e.cash_effect}")
    when = proposal_date or statement_end
    if locked_through and when <= locked_through:
        problems.append("dated in a locked period")
    return problems
