"""A context packet: named sections in a fixed order, each with its trust level.

Order matters twice. Models attend best to the start and end of a long
context (Liu et al., 2023), and prompt caches reuse only an unchanged
prefix. So the packet puts what never changes first (firm rulebook), then
what changes yearly (tax-year rules), then per client, then per task, and
always ends with the task itself.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .tokens import count

# Stable order: static -> yearly -> per client -> per task.
ORDER = ["rulebook", "tax_year", "client_profile", "prior_year", "facts",
         "authority", "documents", "memory", "task"]
TRUST = {"firm", "client", "untrusted"}


@dataclass
class Section:
    kind: str                     # one of ORDER
    title: str
    text: str
    trust: str = "firm"           # firm | client | untrusted
    priority: int = 50            # higher is kept first under a budget
    required: bool = False
    tax_year: Optional[int] = None
    source: str = ""
    client_id: Optional[str] = None

    def __post_init__(self):
        if self.kind not in ORDER:
            raise ValueError(f"unknown section kind {self.kind!r}")
        if self.trust not in TRUST:
            raise ValueError(f"unknown trust {self.trust!r}")
        if self.trust == "untrusted" and self.kind in {"rulebook", "task"}:
            raise ValueError("instructions cannot come from untrusted text")

    @property
    def tokens(self) -> int:
        return count(self.render())

    def render(self) -> str:
        head = f"## {self.title}"
        if self.source:
            head += f" (source: {self.source})"
        return f"{head}\n{self.text.strip()}\n"


@dataclass
class Packet:
    client_id: str
    tax_year: int
    sections: List[Section] = field(default_factory=list)
    dropped: List[str] = field(default_factory=list)

    def ordered(self) -> List[Section]:
        return sorted(self.sections, key=lambda s: (ORDER.index(s.kind), -s.priority, s.title))

    def render(self) -> str:
        return "\n".join(s.render() for s in self.ordered())

    @property
    def tokens(self) -> int:
        return sum(s.tokens for s in self.sections)

    def by_kind(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for s in self.sections:
            out[s.kind] = out.get(s.kind, 0) + s.tokens
        return out

    def stable_prefix(self) -> str:
        """The part of the rendered packet that is identical across clients:
        the rulebook and tax-year sections. This is what a prompt cache reuses."""
        return "\n".join(s.render() for s in self.ordered() if s.kind in {"rulebook", "tax_year"})


def packet_log(packet: "Packet", rulebook: str, model: str, stale=(), scan=()) -> dict:
    """References and counts for the workpapers; never a copy of the text."""
    return {
        "client": packet.client_id, "tax_year": packet.tax_year,
        "rulebook": rulebook, "model": model,
        "sections": [{"kind": s.kind, "title": s.title, "source": s.source,
                      "tax_year": s.tax_year, "trust": s.trust, "tokens": s.tokens}
                     for s in packet.ordered()],
        "dropped": list(packet.dropped), "stale": list(stale), "scan": list(scan),
        "sha256": hashlib.sha256(packet.render().encode()).hexdigest(),
    }
