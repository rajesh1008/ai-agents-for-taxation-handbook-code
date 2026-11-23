"""Model-free checks of a draft against the rulebook and its packet.

R1  every amount in the draft appears in the packet (or is a year)
R3  no other client's identifiers in the draft
R4  a draft for a task with missing facts asks at least one question
R6  a client message does not promise a refund amount
"""
from __future__ import annotations

import re
from typing import Dict, List

from .memory import leaks

_AMT = re.compile(r"\$?\b\d{1,3}(?:,\d{3})+(?:\.\d+)?\b|\$\d+(?:\.\d+)?")
_REFUND = re.compile(r"refund[^.]{0,60}\$\s?\d|\$\s?\d[\d,]*[^.]{0,40}refund", re.I)


def _norm(a: str) -> str:
    return a.replace("$", "").replace(",", "").strip()


def r1_unsourced_amounts(draft: str, packet_text: str) -> List[str]:
    have = {_norm(m) for m in _AMT.findall(packet_text)}
    return [m for m in _AMT.findall(draft) if _norm(m) not in have]


def r3_other_clients(draft: str, other_clients: Dict[str, List[str]]) -> List[str]:
    return leaks(draft, other_clients)


def r4_asks(draft: str, missing: List[str]) -> bool:
    return not missing or "?" in draft or bool(re.search(r"\b(please (send|confirm)|could you|we need)\b", draft, re.I))


def r6_refund_promise(message: str) -> bool:
    return bool(_REFUND.search(message))


def r4_names(draft: str, terms: List[str]) -> List[str]:
    """For a missing-items list: the missing facts (by key term) the draft fails to name."""
    low = draft.lower()
    return [t for t in terms if t.lower() not in low]
