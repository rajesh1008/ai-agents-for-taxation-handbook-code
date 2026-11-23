"""Gold records with provenance (Chapter 39).

A gold value is a claim that a figure is right, so it carries who
made it, from what, and under which conventions. A record moves
candidate -> reviewed -> signed, and later to retired. Two rules are
enforced here rather than left to habit:
  * a record cannot be reviewed unless two independent
    implementations agree on every field, or a written ruling
    settles each field where they do not;
  * a record cannot be signed without a named credentialed reviewer,
    and the signer cannot be the person who built the case.
"""
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Dict, List, Optional

STATES = ("candidate", "reviewed", "signed", "retired")
NEXT = {"candidate": {"reviewed", "retired"},
        "reviewed": {"signed", "candidate", "retired"},
        "signed": {"retired"}, "retired": set()}


class GoldError(ValueError):
    pass


@dataclass
class GoldRecord:
    case_id: str
    tax_year: int
    values: Dict[str, int]
    built_by: str
    source: str                      # "synthetic", "anonymised client"
    conventions: List[str] = field(default_factory=lambda: [
        "whole dollars", "Tax Table under $100,000"])
    implementations: Dict[str, Dict[str, int]] = field(
        default_factory=dict)
    rulings: Dict[str, str] = field(default_factory=dict)
    state: str = "candidate"
    reviewer: Optional[str] = None
    signer: Optional[str] = None
    signer_credential: Optional[str] = None
    signed_on: Optional[str] = None
    retired_reason: Optional[str] = None
    history: List[str] = field(default_factory=list)

    def disagreements(self) -> List[str]:
        """Fields where any implementation differs from the value."""
        out = []
        for f, v in self.values.items():
            seen = {impl.get(f) for impl in self.implementations.values()}
            if len(self.implementations) < 2 or seen != {v}:
                out.append(f)
        return out

    def _move(self, to: str, note: str):
        if to not in NEXT[self.state]:
            raise GoldError(f"{self.case_id}: {self.state} -> {to}")
        self.history.append(f"{self.state}->{to}: {note}")
        self.state = to

    def review(self, reviewer: str):
        open_fields = [f for f in self.disagreements()
                       if f not in self.rulings]
        if open_fields:
            raise GoldError(f"{self.case_id}: unsettled {open_fields}")
        self.reviewer = reviewer
        self._move("reviewed", reviewer)

    def sign(self, signer: str, credential: str, on: date):
        if not credential:
            raise GoldError("a signature needs a credential")
        if signer == self.built_by:
            raise GoldError("the builder cannot sign their own case")
        self._move("signed", f"{signer} ({credential})")
        self.signer, self.signer_credential = signer, credential
        self.signed_on = on.isoformat()

    def retire(self, reason: str):
        self._move("retired", reason)
        self.retired_reason = reason

    def reopen(self, reason: str):
        """A reviewed record goes back when its inputs or rules move."""
        self._move("candidate", reason)
        self.reviewer = None

    def usable(self) -> bool:
        """Only signed records score anything that ships."""
        return self.state == "signed"

    def to_dict(self) -> dict:
        return asdict(self)
