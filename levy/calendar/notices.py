"""Notices: what each one is, how long there is to respond, and the case lifecycle.

US windows are counted from the date printed on the notice (IRS publications; IRC 6212,
6213, 6320, 6330). India windows are under the 1961 Act for returns of AY 2026-27 and
earlier (s.143(1)(a) proviso, s.246A/249 appeals). Every communication from the Indian
department must carry a Document Identification Number (DIN; CBDT Circular 19/2019).
"""
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional

from .deadlines import respond_by


@dataclass(frozen=True)
class NoticeType:
    code: str
    what: str
    days: Optional[int]          # response window from notice date
    days_abroad: Optional[int]
    if_ignored: str
    kind: str                    # proposal, bill, math_error, deficiency, levy, india


NOTICES: Dict[str, NoticeType] = {n.code: n for n in [
    NoticeType("CP2000", "Underreporter proposal: return does not match information returns",
               30, 60, "IRS issues a statutory notice of deficiency", "proposal"),
    NoticeType("CP14", "Balance due on an assessed tax", 21, 21,
               "Further notices (CP501, CP503), then intent to levy", "bill"),
    NoticeType("CP11", "Math error: changes made, balance due", 60, 60,
               "Assessment stands; abatement right lapses", "math_error"),
    NoticeType("CP12", "Math error: changes made, refund changed", 60, 60,
               "Assessment stands; abatement right lapses", "math_error"),
    NoticeType("CP3219A", "Statutory notice of deficiency (90-day letter)", 90, 150,
               "Tax assessed; Tax Court route closed", "deficiency"),
    NoticeType("CP504", "Notice of intent to levy (state refund, certain assets)", None,
               None, "Levy on state refund; further enforcement", "levy"),
    NoticeType("LT11", "Final notice of intent to levy; right to a CDP hearing", 30, 30,
               "Levy may proceed; equivalent hearing only", "levy"),
    NoticeType("IN-143(1)(a)", "India: proposed prima facie adjustment before intimation",
               30, 30, "Adjustment made in the intimation", "india"),
    NoticeType("IN-143(1)", "India: intimation after processing", 30, 30,
               "Appeal window to CIT(A) closes; rectification (s.154) may remain",
               "india"),
]}


def deadline(code: str, notice_date: date, abroad: bool = False) -> Optional[date]:
    n = NOTICES[code]
    days = n.days_abroad if abroad else n.days
    if days is None:
        return None
    if n.kind == "india":
        from datetime import timedelta
        return notice_date + timedelta(days=days)   # no US holiday rule in India
    return respond_by(notice_date, days)


# Lifecycle: a notice case is always in exactly one state; transitions have owners.
TRANSITIONS = {
    "received": {"verified": "agent", "suspect": "agent"},
    "suspect": {"verified": "person", "closed": "person"},
    "verified": {"triaged": "agent"},
    "triaged": {"agree": "person", "partly_agree": "person", "disagree": "person"},
    "agree": {"paid": "person"},
    "partly_agree": {"response_sent": "person"},
    "disagree": {"response_sent": "person"},
    "response_sent": {"awaiting": "agent"},
    "awaiting": {"closed": "agent", "escalated": "agent"},
    "paid": {"closed": "agent"},
    "escalated": {"triaged": "person"},
    "closed": {},
}


@dataclass
class NoticeCase:
    client: str
    code: str
    notice_date: date
    state: str = "received"
    history: List[tuple] = field(default_factory=list)

    @property
    def due(self) -> Optional[date]:
        return deadline(self.code, self.notice_date)

    def move(self, to: str, actor: str, note: str = "") -> None:
        allowed = TRANSITIONS[self.state]
        if to not in allowed:
            raise ValueError(f"{self.state} -> {to} is not a transition")
        owner = allowed[to]
        if owner == "person" and actor == "agent":
            raise PermissionError(f"{self.state} -> {to} needs a person")
        self.history.append((self.state, to, actor, note))
        self.state = to


def verify_india_din(communication: dict) -> bool:
    """A departmental communication without a DIN is treated as invalid and never as
    received (CBDT Circular 19/2019)."""
    din = communication.get("din", "")
    return bool(din) and len(din) >= 15
