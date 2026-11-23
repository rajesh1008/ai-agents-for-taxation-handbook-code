"""The incident runbook as a state machine (Chapter 50).

States follow NIST SP 800-61r3's Respond and Recover functions as a
small firm runs them. Guards stop the two failures that hurt most:
closing an incident with a notice still undecided, and recovering
before the access that was abused is revoked.
"""
from dataclasses import dataclass, field
from typing import Dict, List

STATES = ["reported", "triaged", "contained", "eradicated", "recovered",
          "closed"]
NEXT = {"reported": {"triaged", "closed"},       # closed = false alarm
        "triaged": {"contained"},
        "contained": {"eradicated"},
        "eradicated": {"recovered"},
        "recovered": {"closed"}}


class GuardError(Exception):
    pass


@dataclass
class Case:
    state: str = "reported"
    severity: str = ""
    credentials_revoked: bool = False
    scope_known: bool = False
    false_alarm_reason: str = ""
    obligations: List[str] = field(default_factory=list)
    decisions: Dict[str, str] = field(default_factory=dict)
    lessons_eval_ids: List[str] = field(default_factory=list)
    history: List[str] = field(default_factory=list)

    def move(self, to: str):
        if to not in NEXT.get(self.state, set()):
            raise GuardError(f"{self.state} -> {to} not allowed")
        if to == "triaged" and not self.severity:
            raise GuardError("triage needs a severity")
        if to == "contained" and not self.credentials_revoked:
            raise GuardError("containment needs the abused access revoked")
        if to == "eradicated" and not self.scope_known:
            raise GuardError("eradication needs the scope established")
        if to == "closed":
            if self.state == "reported" and not self.false_alarm_reason:
                raise GuardError("closing unreported work needs a reason")
            if self.state == "recovered":
                open_ = [o for o in self.obligations
                         if o not in self.decisions]
                if open_:
                    raise GuardError(f"undecided notices: {open_}")
                if not self.lessons_eval_ids:
                    raise GuardError("closing needs at least one new eval")
        self.history.append(f"{self.state}->{to}")
        self.state = to
