"""A threat model as data (Chapter 44).

Components sit in trust zones; flows carry classes of data between
them. From that model the code derives three things a reviewer would
otherwise work out by hand, and gets wrong when the system changes:

- trust-boundary crossings (a flow between zones);
- STRIDE threats per element, using the per-element table from
  Microsoft's STRIDE-per-element practice (Shostack, 2014): external
  entities S, R; processes S, T, R, I, D, E; data stores T, R, I, D;
  data flows T, I, D;
- for each agent, the three properties of the "lethal trifecta"
  (Willison, 2025) and the "Agents Rule of Two" (Meta, 2025): it reads
  untrusted input (directly or through anything derived from it), it
  can reach private data, and it can change state or communicate
  outside the firm.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple

STRIDE_PER_ELEMENT = {
    "external": "SR",
    "process": "STRIDE",
    "agent": "STRIDE",
    "store": "TRID",
    "flow": "TID",
}
STRIDE_NAMES = {"S": "Spoofing", "T": "Tampering", "R": "Repudiation",
                "I": "Information disclosure", "D": "Denial of service",
                "E": "Elevation of privilege"}
PRIVATE = {"pii", "return", "bank", "credentials", "client_text"}
OUTWARD = {"communicate", "file", "money", "write"}


@dataclass(frozen=True)
class Component:
    name: str
    kind: str            # external | process | agent | store
    zone: str            # e.g. internet, portal, firm, vendor, authority


@dataclass(frozen=True)
class Flow:
    src: str
    dst: str
    data: Tuple[str, ...]   # data classes, e.g. ("client_text",)
    untrusted: bool = False  # content an outsider can write


@dataclass(frozen=True)
class Tool:
    agent: str
    name: str
    effect: str          # read | draft | communicate | write | file | money
    data: Tuple[str, ...] = ()
    reaches_outside: bool = False   # result or effect leaves the firm
    arg_chooses_subject: bool = False  # model picks whose data


@dataclass
class Model:
    components: Dict[str, Component] = field(default_factory=dict)
    flows: List[Flow] = field(default_factory=list)
    tools: List[Tool] = field(default_factory=list)

    def add(self, *cs: Component) -> "Model":
        for c in cs:
            self.components[c.name] = c
        return self

    def crossings(self) -> List[Flow]:
        z = {n: c.zone for n, c in self.components.items()}
        return [f for f in self.flows if z[f.src] != z[f.dst]]

    def stride(self) -> List[Tuple[str, str, str]]:
        """(element, letter, reason) for every applicable threat."""
        out = []
        for c in self.components.values():
            for k in STRIDE_PER_ELEMENT[c.kind]:
                out.append((c.name, k, STRIDE_NAMES[k]))
        for f in self.crossings():
            for k in STRIDE_PER_ELEMENT["flow"]:
                out.append((f"{f.src}->{f.dst}", k, STRIDE_NAMES[k]))
        return out

    def tainted(self) -> Set[str]:
        """Nodes whose input can carry outsider-written content: the
        target of an untrusted flow, or of any flow from a tainted
        node. Content derived from untrusted text stays untrusted."""
        t: Set[str] = set()
        changed = True
        while changed:
            changed = False
            for f in self.flows:
                if (f.untrusted or f.src in t) and f.dst not in t:
                    t.add(f.dst)
                    changed = True
        return t

    def trifecta(self, agent: str) -> Dict[str, object]:
        ins = [f for f in self.flows if f.dst == agent]
        tl = [t for t in self.tools if t.agent == agent]
        untrusted = agent in self.tainted()
        private = bool(PRIVATE & ({d for f in ins for d in f.data}
                                  | {d for t in tl for d in t.data}))
        outward = [t.name for t in tl
                   if t.effect in OUTWARD or t.reaches_outside]
        legs = untrusted + private + bool(outward)
        return {"agent": agent, "untrusted_input": untrusted,
                "private_data": private, "outward": outward,
                "legs": legs, "rule_of_two_ok": legs <= 2,
                "subject_from_model": [t.name for t in tl
                                       if t.arg_chooses_subject]}

    def agents(self) -> List[str]:
        return [n for n, c in self.components.items() if c.kind == "agent"]

    def report(self) -> List[Dict[str, object]]:
        return [self.trifecta(a) for a in self.agents()]


def diff(old: "Model", new: "Model") -> Dict[str, List[str]]:
    """What a change to the system did to the threat model: new
    crossings, new tools, and agents whose trifecta legs went up.
    Used in CI so the model is reviewed when the system changes."""
    oc = {(f.src, f.dst, f.data) for f in old.crossings()}
    nc = {(f.src, f.dst, f.data) for f in new.crossings()}
    ot = {(t.agent, t.name, t.effect) for t in old.tools}
    nt = {(t.agent, t.name, t.effect) for t in new.tools}
    legs_up = []
    olds = {r["agent"]: r for r in old.report()}
    for r in new.report():
        before = olds.get(r["agent"], {"legs": 0})["legs"]
        if r["legs"] > before:
            legs_up.append(f"{r['agent']}: {before} -> {r['legs']}")
    os_ = {(t.agent, t.name) for t in old.tools if t.arg_chooses_subject}
    ns = {(t.agent, t.name) for t in new.tools if t.arg_chooses_subject}
    return {"new_crossings": sorted(f"{a}->{b} {d}" for a, b, d in nc - oc),
            "new_tools": sorted(f"{a}.{n} ({e})" for a, n, e in nt - ot),
            "trifecta_up": legs_up,
            "subject_from_model": sorted(f"{a}.{n}" for a, n in ns - os_)}


def needs_review(d: Dict[str, List[str]]) -> bool:
    return any(d.values())


def zones(m: Model) -> Set[str]:
    return {c.zone for c in m.components.values()}
