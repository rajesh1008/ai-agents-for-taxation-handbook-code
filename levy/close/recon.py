"""Bank and card reconciliation: match statement lines to book lines (Chapter 7).

Matching runs in passes from most to least certain. Only the first two passes
auto-match; everything else is a *suggestion* for a person, with a reason.

  1. exact:    same amount, same direction, dates within `days`, one to one
  2. batch:    one bank deposit equals the sum of 2..k book receipts within `days`
  3. suggest:  same amount but outside the date window, or within `tolerance`
               (fees, rounding) inside it; never auto-matched

The reconciliation then proves itself: adjusted bank balance must equal
adjusted book balance, to the cent.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from difflib import SequenceMatcher
from itertools import combinations
from typing import List, Optional, Tuple

from levy.core.money import D, ZERO


@dataclass(frozen=True)
class Txn:
    id: str
    date: date
    amount: object          # signed: + money in, - money out (bank's view of the account)
    text: str = ""

    def __post_init__(self):
        object.__setattr__(self, "amount", D(self.amount))


@dataclass
class Match:
    kind: str               # exact | batch | suggest
    bank: Tuple[str, ...]
    book: Tuple[str, ...]
    reason: str
    score: float = 1.0


@dataclass
class Result:
    matches: List[Match] = field(default_factory=list)
    suggestions: List[Match] = field(default_factory=list)
    unmatched_bank: List[Txn] = field(default_factory=list)
    unmatched_book: List[Txn] = field(default_factory=list)


def _sim(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def match(bank: List[Txn], book: List[Txn], days: int = 3, batch_k: int = 4,
          tolerance: object = "0.00", suggest_days: int = 10) -> Result:
    res = Result()
    tol = D(tolerance)
    bank_left = {t.id: t for t in sorted(bank, key=lambda t: (t.date, t.id))}
    book_left = {t.id: t for t in sorted(book, key=lambda t: (t.date, t.id))}

    # pass 1: exact one-to-one, nearest date first, then best text similarity
    for b in list(bank_left.values()):
        cands = [k for k in book_left.values()
                 if k.amount == b.amount and abs((k.date - b.date).days) <= days]
        if not cands:
            continue
        best = min(cands, key=lambda k: (abs((k.date - b.date).days), -_sim(k.text, b.text), k.id))
        res.matches.append(Match("exact", (b.id,), (best.id,),
                                 f"amount {b.amount} and date within {days} days"))
        del bank_left[b.id], book_left[best.id]

    # pass 2: one bank deposit = several book receipts (card batches, cash bags)
    for b in list(bank_left.values()):
        if b.amount <= 0:
            continue
        pool = [k for k in book_left.values()
                if k.amount > 0 and 0 <= (b.date - k.date).days <= days]
        pool = sorted(pool, key=lambda k: (k.date, k.id))[:12]   # bound the search
        found = None
        for r in range(2, batch_k + 1):
            for combo in combinations(pool, r):
                if sum((k.amount for k in combo), ZERO) == b.amount:
                    found = combo
                    break
            if found:
                break
        if found:
            res.matches.append(Match("batch", (b.id,), tuple(k.id for k in found),
                                     f"deposit equals {len(found)} book receipts"))
            del bank_left[b.id]
            for k in found:
                del book_left[k.id]

    # pass 3: suggestions only
    for b in list(bank_left.values()):
        for k in book_left.values():
            gap = abs((k.date - b.date).days)
            if k.amount == b.amount and gap <= suggest_days:
                res.suggestions.append(Match("suggest", (b.id,), (k.id,),
                                             f"same amount, dates {gap} days apart", 0.6))
            elif gap <= days and tol > 0 and abs(k.amount - b.amount) <= tol \
                    and (k.amount > 0) == (b.amount > 0):
                res.suggestions.append(Match("suggest", (b.id,), (k.id,),
                                             f"amounts differ by {abs(k.amount - b.amount)}", 0.5))
    res.unmatched_bank = list(bank_left.values())
    res.unmatched_book = list(book_left.values())
    return res


@dataclass
class ReconReport:
    statement_end: date
    statement_balance: object
    book_balance: object
    deposits_in_transit: object
    outstanding_payments: object
    bank_only: object            # fees, interest, NSF not yet in books (signed)
    stale: tuple = ()            # book items outstanding longer than a real timing item could be

    @property
    def adjusted_bank(self):
        return self.statement_balance + self.deposits_in_transit - self.outstanding_payments

    @property
    def adjusted_book(self):
        return self.book_balance + self.bank_only

    @property
    def difference(self):
        return self.adjusted_bank - self.adjusted_book

    @property
    def balances(self) -> bool:
        """The arithmetic ties. Always true if every unmatched item is called 'timing'."""
        return self.difference == 0

    @property
    def reconciled(self) -> bool:
        """Ties AND nothing is hiding in the timing columns: no stale book items,
        no bank-only items left unrecorded."""
        return self.difference == 0 and not self.stale and self.bank_only == 0


def report(res: Result, statement_end: date, statement_balance, book_balance,
           stale_days: int = 30) -> ReconReport:
    """Book items not yet on the statement are timing items; bank items not in books are bank-only.

    A deposit in transit or an outstanding cheque clears within days or weeks.
    A book item still unmatched `stale_days` after its date is not timing; it is
    an error (a duplicate, a fabricated entry, a forced adjustment) until proved otherwise.
    """
    dit = sum((t.amount for t in res.unmatched_book if t.amount > 0 and t.date <= statement_end), ZERO)
    out = -sum((t.amount for t in res.unmatched_book if t.amount < 0 and t.date <= statement_end), ZERO)
    bank_only = sum((t.amount for t in res.unmatched_bank if t.date <= statement_end), ZERO)
    stale = tuple(t.id for t in res.unmatched_book
                  if t.date <= statement_end and (statement_end - t.date).days > stale_days)
    return ReconReport(statement_end, D(statement_balance), D(book_balance), dit, out, bank_only, stale)
