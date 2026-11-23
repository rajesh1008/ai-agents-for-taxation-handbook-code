"""Double-entry ledger model used by Levy (Chapter 6).

Rules enforced here, not by convention:
  * money is Decimal, never float;
  * every journal entry balances (sum of debits == sum of credits) before it posts;
  * a posted entry is never edited, only reversed;
  * nothing posts into a locked (closed) period.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Dict, Iterable, List, Optional, Tuple

from levy.core.money import D, ZERO, cents


class AccountType(Enum):
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    INCOME = "income"
    EXPENSE = "expense"

    @property
    def normal_debit(self) -> bool:
        """Assets and expenses increase with debits; the rest with credits."""
        return self in (AccountType.ASSET, AccountType.EXPENSE)


@dataclass(frozen=True)
class Account:
    code: str
    name: str
    type: AccountType
    parent: Optional[str] = None


@dataclass(frozen=True)
class Line:
    account: str
    debit: object = ZERO
    credit: object = ZERO
    memo: str = ""

    def __post_init__(self):
        object.__setattr__(self, "debit", cents(D(self.debit)))
        object.__setattr__(self, "credit", cents(D(self.credit)))
        if self.debit < 0 or self.credit < 0:
            raise ValueError("debits and credits are non-negative")
        if (self.debit > 0) == (self.credit > 0):
            raise ValueError("a line is either a debit or a credit")


class Status(Enum):
    DRAFT = "draft"
    POSTED = "posted"
    RECONCILED = "reconciled"
    VOIDED = "voided"


# The transaction lifecycle (Figure 6.2). Anything not listed is illegal.
TRANSITIONS = {
    Status.DRAFT: {Status.POSTED, Status.VOIDED},
    Status.POSTED: {Status.RECONCILED, Status.VOIDED},
    Status.RECONCILED: set(),   # un-reconcile is a separate, logged action
    Status.VOIDED: set(),
}


class LedgerError(Exception):
    pass


@dataclass
class JournalEntry:
    id: str
    date: date
    memo: str
    lines: List[Line]
    source: str = "manual"          # e.g. "qbo:JournalEntry/187", "bank:2025-03-04#12"
    evidence: Tuple[str, ...] = ()  # document ids that support the entry
    status: Status = Status.DRAFT
    reverses: Optional[str] = None

    def totals(self) -> Tuple:
        dr = sum((l.debit for l in self.lines), ZERO)
        cr = sum((l.credit for l in self.lines), ZERO)
        return dr, cr

    def balanced(self) -> bool:
        dr, cr = self.totals()
        return dr == cr and dr > 0

    def move(self, to: Status) -> None:
        if to not in TRANSITIONS[self.status]:
            raise LedgerError(f"{self.id}: {self.status.value} -> {to.value} not allowed")
        self.status = to


@dataclass
class Ledger:
    accounts: Dict[str, Account] = field(default_factory=dict)
    entries: Dict[str, JournalEntry] = field(default_factory=dict)
    locked_through: Optional[date] = None

    # ---- set-up -------------------------------------------------------
    def add_account(self, a: Account) -> None:
        if a.code in self.accounts:
            raise LedgerError(f"duplicate account {a.code}")
        if a.parent and a.parent not in self.accounts:
            raise LedgerError(f"unknown parent {a.parent}")
        self.accounts[a.code] = a

    # ---- posting ------------------------------------------------------
    def post(self, je: JournalEntry) -> JournalEntry:
        if je.id in self.entries:
            raise LedgerError(f"duplicate entry id {je.id}")
        if self.locked_through and je.date <= self.locked_through:
            raise LedgerError(f"{je.id}: period closed through {self.locked_through}")
        for l in je.lines:
            if l.account not in self.accounts:
                raise LedgerError(f"{je.id}: unknown account {l.account}")
        if not je.balanced():
            dr, cr = je.totals()
            raise LedgerError(f"{je.id}: unbalanced, debits {dr} credits {cr}")
        je.move(Status.POSTED)
        self.entries[je.id] = je
        return je

    def reverse(self, entry_id: str, on: date, why: str) -> JournalEntry:
        """Correct a posted entry by posting its mirror image, never by editing."""
        orig = self.entries[entry_id]
        if orig.status is Status.VOIDED:
            raise LedgerError(f"{entry_id} already voided")
        mirror = [Line(l.account, debit=l.credit, credit=l.debit, memo="reversal")
                  for l in orig.lines]
        rev = JournalEntry(f"{entry_id}-R", on, f"Reverse {entry_id}: {why}", mirror,
                           source="reversal", evidence=orig.evidence, reverses=entry_id)
        return self.post(rev)

    def lock(self, through: date) -> None:
        if self.locked_through and through < self.locked_through:
            raise LedgerError("cannot move the lock date backwards without a reopen")
        self.locked_through = through

    # ---- reading ------------------------------------------------------
    def _live(self, start: Optional[date], end: Optional[date]) -> Iterable[JournalEntry]:
        for je in self.entries.values():
            if je.status is Status.VOIDED:
                continue
            if start and je.date < start:
                continue
            if end and je.date > end:
                continue
            yield je

    def balance(self, code: str, start: Optional[date] = None,
                end: Optional[date] = None) -> object:
        """Balance in the account's normal direction (positive = normal)."""
        a = self.accounts[code]
        dr = cr = ZERO
        for je in self._live(start, end):
            for l in je.lines:
                if l.account == code:
                    dr += l.debit
                    cr += l.credit
        return dr - cr if a.type.normal_debit else cr - dr

    def trial_balance(self, end: Optional[date] = None) -> List[Tuple[str, object, object]]:
        rows = []
        for code, a in sorted(self.accounts.items()):
            b = self.balance(code, end=end)
            if b == 0:
                continue
            debit_side = (b > 0) == a.type.normal_debit
            rows.append((code, abs(b) if debit_side else ZERO, ZERO if debit_side else abs(b)))
        return rows

    def tb_ties(self, end: Optional[date] = None) -> bool:
        rows = self.trial_balance(end)
        return sum(r[1] for r in rows) == sum(r[2] for r in rows)
