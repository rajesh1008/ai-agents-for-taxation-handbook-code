"""The month-end close as evidence gates (Chapter 7).

A gate passes only when (a) every required piece of evidence is attached and
(b) its check returns no findings. A failed gate blocks every later gate that
depends on it. The close is complete when all gates pass and a named person
signs it off; only then may the period be locked.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Dict, List, Optional


class GateState(Enum):
    WAITING = "waiting"       # dependencies not yet passed
    OPEN = "open"             # ready to work
    BLOCKED = "blocked"       # evidence missing or findings present
    PASSED = "passed"


@dataclass
class Gate:
    key: str
    title: str
    needs: List[str]                         # evidence kinds required
    after: List[str] = field(default_factory=list)
    check: Optional[Callable[[Dict], List[str]]] = None


TEN_STEPS = [
    Gate("cutoff", "1. Cut-off: period dates, late items listed", ["cutoff_memo"]),
    Gate("capture", "2. Capture and categorise all transactions", ["feed_complete"], ["cutoff"]),
    Gate("bank", "3. Reconcile bank and card accounts", ["bank_statements", "recon_reports"], ["capture"]),
    Gate("ar", "4. Receivables: invoices, receipts, ageing", ["ar_ageing"], ["capture"]),
    Gate("ap", "5. Payables: bills, payments, ageing", ["ap_ageing"], ["capture"]),
    Gate("payroll", "6. Payroll: registers tie to GL and filings", ["payroll_register"], ["capture"]),
    Gate("salestax", "7. Sales tax: liability ties to returns", ["salestax_return"], ["bank"]),
    Gate("adjust", "8. Accruals, prepaids, depreciation", ["adjusting_schedule"], ["bank", "ar", "ap", "payroll"]),
    Gate("bsrec", "9. Balance-sheet reconciliations and review", ["bs_recs"], ["adjust", "salestax"]),
    Gate("lock", "10. Sign-off, report, lock the period", ["signoff"], ["bsrec"]),
]


@dataclass
class Close:
    period: str
    gates: List[Gate] = field(default_factory=lambda: list(TEN_STEPS))
    evidence: Dict[str, str] = field(default_factory=dict)     # kind -> document id
    data: Dict = field(default_factory=dict)
    findings: Dict[str, List[str]] = field(default_factory=dict)

    def attach(self, kind: str, doc_id: str) -> None:
        self.evidence[kind] = doc_id

    def state(self) -> Dict[str, GateState]:
        st: Dict[str, GateState] = {}
        for g in self.gates:                     # gates are listed in dependency order
            if any(st[a] is not GateState.PASSED for a in g.after):
                st[g.key] = GateState.WAITING
                continue
            missing = [n for n in g.needs if n not in self.evidence]
            found = g.check(self.data) if g.check else []
            self.findings[g.key] = [f"missing evidence: {m}" for m in missing] + found
            st[g.key] = GateState.BLOCKED if self.findings[g.key] else GateState.PASSED
        return st

    def can_lock(self) -> bool:
        return all(v is GateState.PASSED for v in self.state().values())
