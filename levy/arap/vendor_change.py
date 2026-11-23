"""Vendor bank-detail changes: the control that stops business email compromise.

A request to change where a vendor is paid is never approved from the request
itself. It moves through states, and the payment file uses the new details only
after an out-of-band callback to a number already on file, a second approver who
is not the requester, and a cooling-off period. An agent may draft and route the
request; it may not verify, approve or release.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum


class S(Enum):
    RECEIVED = "received"
    CALLBACK_DONE = "callback verified"
    APPROVED = "approved"
    ACTIVE = "active"
    REJECTED = "rejected"


class ControlError(Exception):
    pass


AGENTS = {"levy"}          # ids that are software, not people
COOLING = timedelta(hours=24)


@dataclass
class ChangeRequest:
    vendor: str
    new_account_last4: str
    source: str                       # e.g. "email from ap@harvestmi11supply.com"
    requested_by: str
    received: datetime
    state: S = S.RECEIVED
    log: list = field(default_factory=list)
    callback_by: str = ""
    approved_by: str = ""
    approved_at: datetime = None

    def _person(self, who):
        if who in AGENTS:
            raise ControlError(f"{who} is an agent; this step needs a person")

    def callback(self, who: str, number_dialled: str, number_on_file: str,
                 confirmed: bool, when: datetime):
        self._person(who)
        if self.state is not S.RECEIVED:
            raise ControlError(f"callback from state {self.state.value}")
        if number_dialled != number_on_file:
            raise ControlError("callback must use the number already on file, "
                               "never one from the request")
        self.callback_by = who
        self.state = S.CALLBACK_DONE if confirmed else S.REJECTED
        self.log.append((when, who, f"callback to {number_on_file}: "
                         f"{'confirmed' if confirmed else 'vendor denies request'}"))

    def approve(self, who: str, when: datetime):
        self._person(who)
        if self.state is not S.CALLBACK_DONE:
            raise ControlError(f"approve from state {self.state.value}")
        if who in (self.requested_by, self.callback_by):
            raise ControlError("approver must differ from requester and caller")
        self.approved_by, self.approved_at, self.state = who, when, S.APPROVED
        self.log.append((when, who, "approved"))

    def activate(self, when: datetime):
        if self.state is not S.APPROVED:
            raise ControlError(f"activate from state {self.state.value}")
        if when - self.approved_at < COOLING:
            raise ControlError("cooling-off period has not passed")
        self.state = S.ACTIVE
        self.log.append((when, "system", "new bank details active"))


def bec_signals(sender: str, reply_to: str, known_domains: set, body: str) -> list:
    """Cheap, explainable red flags on an inbound payment-change email."""
    flags = []
    dom = sender.split("@")[-1].lower()
    if dom not in known_domains:
        close = [k for k in known_domains if _lookalike(dom, k)]
        flags.append(f"sender domain {dom} not on file" +
                     (f" (looks like {close[0]})" if close else ""))
    if reply_to and reply_to.split("@")[-1].lower() != dom:
        flags.append("reply-to differs from sender")
    low = body.lower()
    for w, why in [("urgent", "urgency"), ("today", "urgency"),
                   ("new bank", "bank change"), ("updated banking", "bank change"),
                   ("confidential", "secrecy"), ("do not call", "discourages callback")]:
        if w in low and why not in [f.split(":")[0] for f in flags]:
            flags.append(f"{why}: '{w}'")
    return flags


def _lookalike(a: str, b: str) -> bool:
    sub = str.maketrans({"1": "l", "0": "o"})
    a2, b2 = a.translate(sub).replace("rn", "m"), b.translate(sub).replace("rn", "m")
    if a2 == b2:
        return True
    if abs(len(a) - len(b)) > 2:
        return False
    # edit distance <= 2
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1] <= 2
