"""Readiness states for a client file, with guards and actors.

A file moves from engagement to READY_FOR_PREP only when code can show the
engagement letter is signed, nothing that blocks preparation is open, and every
accepted fact has a source. Consent to use a model is a lane choice: a client
who declines is served by people, because services may not be conditioned on
consent (Rev. Proc. 2013-14, section 5.04).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Tuple


class State(str, Enum):
    PROSPECT = "prospect"
    ENGAGED = "engaged"
    COLLECTING = "collecting"
    WAITING_ON_CLIENT = "waiting on client"
    NEEDS_PERSON = "needs a person"
    READY_FOR_PREP = "ready for preparation"
    ON_HOLD = "on hold"


AGENT, PERSON, CLIENT = "agent", "person", "client"

# (from, to): (who may fire it, guard name)
TRANSITIONS: Dict[Tuple[State, State], Tuple[set, str]] = {
    (State.PROSPECT, State.ENGAGED): ({PERSON}, "letter_signed"),
    (State.ENGAGED, State.COLLECTING): ({AGENT, PERSON}, "lane_chosen"),
    (State.COLLECTING, State.WAITING_ON_CLIENT): ({AGENT, PERSON}, "question_sent"),
    (State.WAITING_ON_CLIENT, State.COLLECTING): ({AGENT, PERSON, CLIENT}, "reply_received"),
    (State.COLLECTING, State.NEEDS_PERSON): ({AGENT, PERSON}, "reason_given"),
    (State.WAITING_ON_CLIENT, State.NEEDS_PERSON): ({AGENT, PERSON}, "reason_given"),
    (State.NEEDS_PERSON, State.COLLECTING): ({PERSON}, "reason_given"),
    (State.COLLECTING, State.READY_FOR_PREP): ({PERSON}, "nothing_blocking"),
    (State.READY_FOR_PREP, State.COLLECTING): ({AGENT, PERSON}, "reason_given"),
    (State.WAITING_ON_CLIENT, State.ON_HOLD): ({PERSON}, "reason_given"),
    (State.ON_HOLD, State.COLLECTING): ({PERSON}, "reason_given"),
}


class TransitionError(Exception):
    pass


@dataclass
class File:
    client_id: str
    state: State = State.PROSPECT
    letter_signed: bool = False
    lane: str = ""                       # "agent" (model consent on file) or "people"
    blocking_open: List[str] = field(default_factory=list)
    unsourced: List[str] = field(default_factory=list)
    journal: List[dict] = field(default_factory=list)

    def guard(self, name: str, reason: str) -> bool:
        return {
            "letter_signed": self.letter_signed,
            "lane_chosen": self.lane in ("agent", "people"),
            "question_sent": True,
            "reply_received": True,
            "reason_given": bool(reason.strip()),
            "nothing_blocking": not self.blocking_open and not self.unsourced,
        }[name]

    def move(self, to: State, actor: str, reason: str = "") -> None:
        key = (self.state, to)
        if key not in TRANSITIONS:
            raise TransitionError(f"no transition {self.state.value} -> {to.value}")
        actors, guard = TRANSITIONS[key]
        if actor not in actors:
            raise TransitionError(f"{actor} may not move {self.state.value} -> {to.value}")
        if not self.guard(guard, reason):
            raise TransitionError(f"guard failed: {guard}")
        self.journal.append({"from": self.state.value, "to": to.value, "actor": actor, "reason": reason,
                             "at": datetime.now().isoformat(timespec="seconds")})
        self.state = to
