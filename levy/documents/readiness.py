"""The readiness check: is a client's document set complete enough to
start preparing the return?

Expected documents come from last year's return (every source document
that fed a line) plus what the client told us changed. Each expected
item is MISSING, RECEIVED (read, not yet verified) or VERIFIED (every
required field confirmed or auto-accepted). Anything received that was
not expected is SURPRISE, which is often the most useful line in the
report: a new account, a new employer, a new state.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Status(str, Enum):
    MISSING = "missing"
    RECEIVED = "received"
    VERIFIED = "verified"
    NOT_EXPECTED = "no longer expected"
    SURPRISE = "surprise"


@dataclass(frozen=True)
class Expected:
    key: str          # e.g. "W-2:Tessellate Software Inc:James"
    form: str
    payer: str
    why: str          # which prior-year line or client answer creates it
    available: str    # when the payer must furnish it (MM-DD of filing year)


@dataclass
class Readiness:
    client: str
    items: dict = field(default_factory=dict)       # key -> Status
    notes: dict = field(default_factory=dict)

    @property
    def ready(self) -> bool:
        return all(s in (Status.VERIFIED, Status.NOT_EXPECTED)
                   for k, s in self.items.items())

    def blockers(self):
        return [k for k, s in self.items.items()
                if s in (Status.MISSING, Status.RECEIVED, Status.SURPRISE)]


def check(client: str, expected, received: dict, verified: set,
          dropped: set = frozenset()) -> Readiness:
    """received: key -> document id; verified: keys whose fields are all
    confirmed; dropped: keys the client says no longer apply (account
    closed, job ended before the year began)."""
    r = Readiness(client)
    keys = {e.key for e in expected}
    for e in expected:
        if e.key in dropped:
            r.items[e.key] = Status.NOT_EXPECTED
        elif e.key in verified:
            r.items[e.key] = Status.VERIFIED
        elif e.key in received:
            r.items[e.key] = Status.RECEIVED
        else:
            r.items[e.key] = Status.MISSING
            r.notes[e.key] = (f"{e.why}; payer must furnish by {e.available}"
                              if e.available[:1].isdigit()
                              else f"{e.why}; request it from the client")
    for k in received:
        if k not in keys:
            r.items[k] = Status.SURPRISE
            r.notes[k] = "not on last year's return: ask what changed"
    return r
