"""Generator-verifier: a model drafts, deterministic checks verify, and the
verifier's findings go back to the generator for a bounded number of retries.
Anything still failing goes to a person with the findings attached."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List


@dataclass
class Attempt:
    text: str
    findings: List[str]


@dataclass
class Outcome:
    accepted: bool
    attempts: List[Attempt] = field(default_factory=list)

    @property
    def final(self) -> str:
        return self.attempts[-1].text if self.attempts else ""


def generate_verify(generate: Callable[[str], str], verify: Callable[[str], List[str]],
                    max_tries: int = 3) -> Outcome:
    out = Outcome(False)
    feedback = ""
    for _ in range(max_tries):
        text = generate(feedback)
        findings = verify(text)
        out.attempts.append(Attempt(text, findings))
        if not findings:
            out.accepted = True
            return out
        feedback = "A checker found these problems in your last draft:\n- " + "\n- ".join(findings) + \
            "\nWrite the draft again and fix every problem."
    return out
