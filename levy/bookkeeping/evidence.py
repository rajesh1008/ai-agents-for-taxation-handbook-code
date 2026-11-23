"""The close evidence pack: what a reviewer needs to sign off a month.

The pack is built from records, never from a model's summary of them: the
reconciliation report, every exception and how it was resolved, every proposal
and who decided it, categorisation statistics by stage, and the open items. A
model may write the cover note, and `check_numbers` verifies that every figure
in the note appears in the pack.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Sequence


ZEROES = ("0.00", "0", 0, Decimal("0"))


@dataclass
class Pack:
    period: str
    reconciliation: Dict[str, object]
    exceptions: List[Dict[str, object]]
    proposals: List[Dict[str, object]]
    categorisation: Dict[str, object]
    open_items: List[str]
    sign_off: Dict[str, str] = field(default_factory=dict)

    def figures(self) -> set:
        """Every number that appears anywhere in the pack, normalised."""
        text = repr(self.__dict__)
        return {_norm(m) for m in re.findall(r"-?\d[\d,]*\.?\d*", text) if _norm(m) is not None}

    def ready_for_sign_off(self) -> List[str]:
        why = []
        if self.reconciliation.get("difference") not in ZEROES:
            why.append("reconciliation does not tie")
        if any(p.get("state") == "proposed" for p in self.proposals):
            why.append("proposals awaiting a decision")
        if any(not e.get("resolution") for e in self.exceptions):
            why.append("exceptions without a resolution")
        return why

    def to_markdown(self) -> str:
        r = self.reconciliation
        lines = [f"# Close evidence pack: {self.period}", "",
                 f"Statement balance {r['statement_balance']}; book balance {r['book_balance']}; "
                 f"difference after adjustments {r['difference']}.", "", "## Exceptions",
                 "| Item | Kind | Resolution |", "|---|---|---|"]
        lines += [f"| {e['id']} | {e['kind']} | {e.get('resolution', '')} |" for e in self.exceptions]
        lines += ["", "## Proposals", "| Key | State | Decided by |", "|---|---|---|"]
        lines += [f"| {p['key']} | {p['state']} | {p.get('decided_by', '')} |" for p in self.proposals]
        lines += ["", "## Categorisation", ", ".join(f"{k}: {v}" for k, v in self.categorisation.items()),
                  "", "## Open items"] + [f"- {o}" for o in self.open_items]
        return "\n".join(lines) + "\n"


def _norm(s: str):
    s = s.replace(",", "").rstrip(".")
    if not s or s in ("-",):
        return None
    try:
        return str(Decimal(s).normalize())
    except Exception:
        return None


def unsigned(figures: set) -> set:
    return {f.lstrip("-") for f in figures if f}


def check_numbers(note: str, allowed: set, ignore: Sequence[str] = ()) -> List[str]:
    """Figures in a note that do not appear in the source records."""
    bad = []
    for m in re.findall(r"\$?-?\d[\d,]*\.?\d*", note):
        n = _norm(m.lstrip("$"))
        if n is None or n in ignore:
            continue
        if n not in allowed and n.lstrip("-") not in unsigned(allowed):
            bad.append(m)
    return bad
