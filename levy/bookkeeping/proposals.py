"""Proposals, never postings: the write boundary.

Agents create proposals. A proposal holds a draft journal entry, the evidence
it relies on, who proposed it and why. Only `approve`, called with a named
person, posts to the ledger, and the person must differ from the proposer.
Each proposal has an idempotency key (usually the bank line or exception id),
so the same proposal cannot be queued or posted twice.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Dict, List, Optional, Sequence, Tuple

from levy.ledger.model import JournalEntry, Ledger, LedgerError, Line, Status

AGENTS = {"levy-bookkeeper", "levy-reconciler", "levy-cleanup"}


class ProposalError(Exception):
    pass


@dataclass
class Proposal:
    key: str                         # idempotency key, e.g. "bank:B26-0412" or "rec:S101"
    entry: JournalEntry              # status DRAFT
    proposer: str
    rationale: str
    evidence: Tuple[str, ...] = ()
    state: str = "proposed"          # proposed | approved | rejected
    decided_by: str = ""
    decided_at: str = ""
    reason: str = ""


@dataclass
class Queue:
    ledger: Ledger
    items: Dict[str, Proposal] = field(default_factory=dict)
    log: List[dict] = field(default_factory=list)

    def check(self, entry: JournalEntry) -> List[str]:
        """What the ledger would refuse, found before a person spends time on it."""
        p = []
        if not entry.balanced():
            dr, cr = entry.totals()
            p.append(f"unbalanced: debits {dr} credits {cr}")
        for l in entry.lines:
            if l.account not in self.ledger.accounts:
                p.append(f"unknown account {l.account}")
        if self.ledger.locked_through and entry.date <= self.ledger.locked_through:
            p.append(f"period closed through {self.ledger.locked_through}")
        if not entry.evidence:
            p.append("no evidence attached")
        return p

    def propose(self, key: str, entry: JournalEntry, proposer: str, rationale: str) -> Proposal:
        if key in self.items:
            raise ProposalError(f"duplicate proposal {key}")
        if entry.status is not Status.DRAFT:
            raise ProposalError("proposals carry draft entries only")
        problems = self.check(entry)
        if problems:
            raise ProposalError("; ".join(problems))
        pr = Proposal(key, entry, proposer, rationale, entry.evidence)
        self.items[key] = pr
        self.log.append(dict(event="proposed", key=key, by=proposer, at=datetime.now().isoformat(timespec="seconds")))
        return pr

    def approve(self, key: str, by: str) -> JournalEntry:
        pr = self.items[key]
        if pr.state != "proposed":
            raise ProposalError(f"{key} already {pr.state}")
        if not by or by in AGENTS:
            raise ProposalError("only a named person may approve")
        if by == pr.proposer:
            raise ProposalError("approver must differ from proposer")
        posted = self.ledger.post(pr.entry)          # the ledger's own checks run again here
        pr.state, pr.decided_by, pr.decided_at = "approved", by, datetime.now().isoformat(timespec="seconds")
        self.log.append(dict(event="approved", key=key, by=by, at=pr.decided_at, entry=posted.id))
        return posted

    def reject(self, key: str, by: str, reason: str) -> None:
        pr = self.items[key]
        if pr.state != "proposed":
            raise ProposalError(f"{key} already {pr.state}")
        if not reason.strip():
            raise ProposalError("a rejection needs a reason")
        pr.state, pr.decided_by, pr.reason = "rejected", by, reason
        self.log.append(dict(event="rejected", key=key, by=by, reason=reason,
                             at=datetime.now().isoformat(timespec="seconds")))

    def open(self) -> List[Proposal]:
        return [p for p in self.items.values() if p.state == "proposed"]


def entry_from_lines(eid: str, on: date, memo: str, lines: Sequence[Tuple[str, str, str]],
                     source: str, evidence: Tuple[str, ...]) -> JournalEntry:
    return JournalEntry(eid, on, memo, [Line(a, debit=d, credit=c) for a, d, c in lines],
                        source=source, evidence=evidence)
