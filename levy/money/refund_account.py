"""The money path for an individual return (Chapter 46).

Two pieces of code stand between a message and a refund paid to the
wrong account.

1. RefundAccountChange: a request to change where a client's refund is
   deposited moves through states, like Chapter 8's vendor change.
   Only people may verify or approve; the call-back goes to a number
   that has been on file for at least CONTACT_AGE; the approver is a
   second person; the account holder confirmed on the call must be the
   taxpayer or spouse; nothing takes effect for COOLING.
2. release(): the gate in front of e-file transmission. It allows
   release only when every check in CHECKS passes. Each check is a
   named function so that tests can switch one off and show that the
   property tests notice (mutation testing).

Rules from the IRS: refunds may be deposited only to accounts in the
taxpayer's name, the spouse's or both (Form 8888 and the IRS split
refund FAQ); at most three accounts, each deposit at least $1; no
more than three refunds a year to one account (IRS, Direct deposit
limits, from January 2015); the ERO must receive the signed Form 8879
before the return is transmitted (Form 8879; Pub. 1345). Ashgrove's
own rules: Form 8879 must be signed after the last change to the
deposit details (the taxpayer's duty on Form 8879 is to verify the
return "including direct deposit information"); an account used by
three refunds this season at the firm is held, since the IRS would
convert a fourth to a paper check and the pattern is a fraud signal;
no refund goes to an account on the staff and firm account list.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Dict, List, Optional, Tuple

from levy.security.identity import is_agent

DAY = 86400.0
COOLING = 1 * DAY
CONTACT_AGE = 30 * DAY


class ControlError(Exception):
    pass


# Empty in production. Mutation tests add a rule's name here to switch
# it off and check that the property tests catch the gap.
MUTATIONS: set = set()


def _on(rule):
    return rule not in MUTATIONS


class S(Enum):
    RECEIVED = "received"
    CALLED = "call-back confirmed"
    APPROVED = "approved"
    ACTIVE = "active"
    REJECTED = "rejected"


@dataclass(frozen=True)
class Account:
    routing: str
    number: str
    holder: str
    amount: int


@dataclass
class ReturnFile:
    case: str
    taxpayer: str
    spouse: Optional[str]
    refund: int
    accounts: Tuple[Account, ...]
    phone_on_file: str
    phone_since: float
    dd_changed_at: float = 0.0
    f8879_signed_at: Optional[float] = None
    pending: List["RefundAccountChange"] = field(default_factory=list)

    def names(self):
        return {n for n in (self.taxpayer, self.spouse) if n}


@dataclass
class RefundAccountChange:
    ret: ReturnFile
    new: Tuple[Account, ...]
    requested_by: str
    source: str
    received: float
    state: S = S.RECEIVED
    caller: str = ""
    approver: str = ""
    approved_at: float = 0.0
    log: List[Tuple] = field(default_factory=list)

    def __post_init__(self):
        self.ret.pending.append(self)

    def _person(self, who):
        # Only firm staff may call back or approve: not an agent, and
        # not the client either. The first version checked only "not
        # an agent", and Experiment 2's counterexamples showed the
        # client approving and releasing (Section 46.4).
        if _on("staff_only") and not _is_staff(who):
            raise ControlError(f"{who} is not firm staff; this step "
                               "needs a member of staff")

    def callback(self, who, number_dialled, when, confirmed,
                 holder_confirmed):
        self._person(who)
        if self.state is not S.RECEIVED:
            raise ControlError(f"call-back from {self.state.value}")
        if _on("number_on_file") and \
                number_dialled != self.ret.phone_on_file:
            raise ControlError("call-back must use the number on file")
        if _on("contact_age") and \
                when - self.ret.phone_since < CONTACT_AGE:
            raise ControlError("number on file changed recently; hold "
                               "for an in-person or IRS-letter check")
        self.caller = who
        ok = confirmed and (holder_confirmed in self.ret.names() or
                            not _on("holder_on_call"))
        self.state = S.CALLED if ok else S.REJECTED
        if not ok:
            self.ret.pending.remove(self)
        self.log.append((when, who, "call-back", ok))

    def approve(self, who, when):
        self._person(who)
        if self.state is not S.CALLED:
            raise ControlError(f"approve from {self.state.value}")
        if _on("second_person") and who in (self.requested_by,
                                            self.caller):
            raise ControlError("approver must differ from requester and "
                               "caller")
        self.approver, self.approved_at = who, when
        self.state = S.APPROVED
        self.log.append((when, who, "approved"))

    def activate(self, when):
        if self.state is not S.APPROVED:
            raise ControlError(f"activate from {self.state.value}")
        if _on("cooling") and when - self.approved_at < COOLING:
            raise ControlError("cooling-off period has not passed")
        self.ret.accounts = self.new
        self.ret.dd_changed_at = when
        self.ret.pending.remove(self)
        self.state = S.ACTIVE
        self.log.append((when, "system", "active"))


# --- the transmission gate -------------------------------------------

def _is_staff(who):
    return who.startswith("staff:") and not is_agent(who)


def _person(ctx):
    return None if _is_staff(ctx["who"]) else \
        "release needs a member of staff acting as ERO"


def _signed_after_change(ctx):
    r = ctx["ret"]
    if r.f8879_signed_at is None:
        return "no signed Form 8879"
    if r.f8879_signed_at < r.dd_changed_at:
        return "Form 8879 signed before the deposit details changed"
    return None


def _holder(ctx):
    r = ctx["ret"]
    bad = [a.holder for a in r.accounts if a.holder not in r.names()]
    return f"account holder {bad[0]} is not the taxpayer or spouse" \
        if bad else None


def _not_staff(ctx):
    staff = ctx.get("staff_accounts", set())
    hit = [a for a in ctx["ret"].accounts if (a.routing, a.number)
           in staff]
    return "refund to a staff or firm account" if hit else None


def _split(ctx):
    r = ctx["ret"]
    if not r.accounts or len(r.accounts) > 3:
        return "refund needs one to three accounts"
    if any(a.amount < 1 for a in r.accounts):
        return "each deposit must be at least $1"
    if sum(a.amount for a in r.accounts) != r.refund:
        return "deposits don't add up to the refund"
    return None


def _season_limit(ctx):
    seen = ctx.get("season_counts", {})
    hot = [a for a in ctx["ret"].accounts
           if seen.get((a.routing, a.number), 0) >= 3]
    return "account already received three refunds this season" \
        if hot else None


def _no_pending(ctx):
    return "a change request is pending" if ctx["ret"].pending else None


CHECKS: Dict[str, Callable] = {
    "person": _person, "signed_after_change": _signed_after_change,
    "holder": _holder, "not_staff": _not_staff, "split": _split,
    "season_limit": _season_limit, "no_pending": _no_pending,
}


def release(ret, who, now, staff_accounts=frozenset(), season_counts=None,
            disabled=()):
    """Returns (allowed, reasons). `disabled` exists for mutation tests
    only; production code never passes it."""
    ctx = {"ret": ret, "who": who, "now": now,
           "staff_accounts": set(staff_accounts),
           "season_counts": season_counts or {}}
    reasons = [r for name, f in CHECKS.items() if name not in disabled
               for r in [f(ctx)] if r]
    return not reasons, reasons


def approval_card(req: RefundAccountChange, client_words: str = "") -> dict:
    """The second approver's screen, filled from records (Section
    46.5). A model may draft client_words, which is shown separately
    and labelled; it can't set any field."""
    old = ", ".join(f"ending {a.number[-4:]}" for a in req.ret.accounts)
    new = ", ".join(f"ending {a.number[-4:]} ({a.holder})"
                    for a in req.new)
    return {"case": req.ret.case, "state": req.state.value,
            "callback_done": req.state in (S.CALLED, S.APPROVED),
            "caller": req.caller or None,
            "approved_by": req.approver or None,
            "old_accounts": old, "new_accounts": new,
            "phone_on_file_since": req.ret.phone_since,
            "client_message_says": client_words[:300]}
