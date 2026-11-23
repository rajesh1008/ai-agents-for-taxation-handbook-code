"""Field-confidence routing.

Every extracted field ends in one of five states. The rule Levy uses:
a money field goes straight onto a return only if it was read with
confidence at or above the threshold AND an independent check
corroborated it (or it came from a born-digital text layer). Confidence
alone is a model's opinion of itself; a check is evidence. By default
names and EINs need corroboration as well (strict_text), because the
commonest OCR layout error is a value read from the neighbouring box.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from levy.documents.checks import corroborated, implicated


class State(str, Enum):
    EXTRACTED = "extracted"
    AUTO_ACCEPTED = "auto-accepted"
    NEEDS_REVIEW = "needs review"
    ASK_CLIENT = "ask client"
    CONFIRMED = "confirmed"


@dataclass
class Decision:
    field: str
    state: State
    reason: str


@dataclass
class Router:
    threshold: float = 0.90
    strict_text: bool = True       # names and EINs need a check too
    log: list = field(default_factory=list)

    def route(self, ex, s, findings) -> dict:
        ok, bad = corroborated(findings), implicated(findings)
        out = {}
        for spec in s.fields:
            n = spec.name
            if n in ("box12", "box14", "box14a", "box14b", "state"):
                continue
            fv = ex.fields.get(n)
            if fv is not None and fv.value is None and fv.raw:
                # something is printed there but it is not a valid value:
                # a person looks at the image before anyone asks the client
                out[n] = Decision(n, State.NEEDS_REVIEW,
                                  f"unparseable {fv.raw!r}: {fv.problem}")
                continue
            if fv is None or fv.value is None:
                if spec.required:
                    why = fv.problem if fv and fv.problem else "missing or unreadable"
                    out[n] = Decision(n, State.ASK_CLIENT, why)
                continue
            if n in bad:
                out[n] = Decision(n, State.NEEDS_REVIEW, "a check failed")
            elif fv.method == "text-layer":
                out[n] = Decision(n, State.AUTO_ACCEPTED, "born-digital text layer")
            elif fv.confidence < self.threshold:
                out[n] = Decision(n, State.NEEDS_REVIEW,
                                  f"confidence {fv.confidence:.2f} < {self.threshold}")
            elif n not in ok and (spec.kind == "money" or self.strict_text):
                out[n] = Decision(n, State.NEEDS_REVIEW,
                                  "no independent check corroborates it")
            else:
                out[n] = Decision(n, State.AUTO_ACCEPTED,
                                  "confident and corroborated"
                                  if n in ok else "confident (non-money)")
        self.log.append((ex.doc_id, {k: v.state.value for k, v in out.items()}))
        return out

    @staticmethod
    def confirm(decision: Decision, who: str, value=None) -> Decision:
        """A person looked at the image and confirmed or corrected it."""
        note = f"confirmed by {who}" + (f" as {value}" if value is not None else "")
        return Decision(decision.field, State.CONFIRMED, note)


def summary(decisions: dict) -> dict:
    c = {}
    for d in decisions.values():
        c[d.state.value] = c.get(d.state.value, 0) + 1
    return c
