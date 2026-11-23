"""Multi-hop questions over the tax graph.

link() finds the graph nodes a question names explicitly: a form line,
a K-1 box, a section. It does not guess: a question that names nothing
the graph knows returns no start node, and the caller falls back to
passage retrieval (Chapter 16).

authority_for() walks from a line down the flow of the return, collects
the provisions that govern or limit each line reached, then takes one
step along the statute's own CITES and USES_TERM edges. Every provision
returned carries the path that justified it, so the reviewer can see
*why* 1366(d)(1) is in an answer about a section 179 deduction.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .graph import Step, TaxGraph

_FORM_ALIASES = [
    (r"schedule k-1|k-1", "K-1(1120-S)"),
    (r"schedule k(?!-)\b", "1120-S:K"),
    (r"schedule c", "SchC"), (r"schedule d", "SchD"),
    (r"schedule e", "SchE"), (r"schedule a", "SchA"),
    (r"form 8949", "8949"), (r"form 2441", "2441"),
    (r"w-2", "W-2"), (r"form 4562", "4562"), (r"form 8995", "8995"),
]
_NUM = r"(?:line|box)\s+(\d+[a-z]?)(?:\s*,?\s*code\s+([A-Z]{1,2}))?"


def link(question: str, tg: TaxGraph):
    """Start nodes named in the question, in order of mention."""
    q = question
    low = q.lower()
    found = []
    for rx, form in _FORM_ALIASES:
        for m in re.finditer(rx, low):
            tail = q[m.end():m.end() + 40]
            n = re.search(_NUM, tail, flags=re.I)
            if form == "1120-S:K":
                if n:
                    cand = f"1120-S:K{n.group(1).lower()}"
                    if cand in tg.g:
                        found.append((m.start(), cand))
                continue
            if n:
                line = n.group(1)
                code = n.group(2)
                cand = f"{form}:{line}{code or ''}"
                if cand not in tg.g and code:
                    cand = f"{form}:{line}{code.upper()}"
                if cand in tg.g:
                    found.append((m.start(), cand))
                    continue
            if form == "8949" and "8949:totals" in tg.g:
                found.append((m.start(), "8949:totals"))
    for m in re.finditer(r"section\s+(\d+[A-Z]?)((?:\([a-zA-Z0-9]+\))*)", q):
        pid = "us/irc/" + m.group(1) + "".join(
            "/" + x for x in re.findall(r"\(([a-zA-Z0-9]+)\)", m.group(2)))
        if pid in tg.g:
            found.append((m.start(), pid))
    out = []
    for _, n in sorted(found):
        if n not in out:
            out.append(n)
    return out


@dataclass
class Found:
    provision: str
    path: list = field(default_factory=list)       # list[Step]
    via: str = ""                                  # "form" | "statute"

    def why(self) -> str:
        return " ; ".join(str(s) for s in self.path)


def authority_for(tg: TaxGraph, start: str, statute_steps: int = 1,
                  max_flow_hops: int = 12):
    """Provisions that govern or limit start and the lines it flows to."""
    found: dict[str, Found] = {}
    if tg.type(start) == "Provision":
        found[start] = Found(start, [], "named")
        lines = {}
    else:
        lines = tg.walk(start, {"FLOWS_TO"}, max_hops=max_flow_hops)
    for line, path in lines.items():
        for st in tg.out(line, {"GOVERNED_BY", "LIMITED_BY"}):
            if st.dst not in found:
                found[st.dst] = Found(st.dst, path + [st], "form")
    frontier = list(found.values())
    for _ in range(statute_steps):
        nxt = []
        for f in frontier:
            # a provision's references include those made in its own
            # paragraphs: 3102(f) cites 3101(b)(2) from 3102(f)(1)
            for src in [f.provision] + tg.descendants(f.provision):
                for st in tg.out(src, {"CITES", "USES_TERM"}):
                    if st.dst not in found and not st.dst.startswith(
                            f.provision + "/"):
                        found[st.dst] = Found(st.dst, f.path + [st], "statute")
                        nxt.append(found[st.dst])
        frontier = nxt
    return list(found.values())


def downstream(tg: TaxGraph, start: str):
    """Where a line ends up: the lines reached, terminal ones last."""
    paths = tg.walk(start, {"FLOWS_TO"}, max_hops=12)
    return sorted(paths, key=lambda n: len(paths[n]))


def upstream(tg: TaxGraph, line: str):
    """Every line that feeds this one, nearest first."""
    seen, frontier, out = {line}, [line], []
    while frontier:
        nxt = []
        for n in frontier:
            for st in tg.into(n, {"FLOWS_TO"}):
                if st.src not in seen:
                    seen.add(st.src)
                    out.append(st.src)
                    nxt.append(st.src)
        frontier = nxt
    return out


def hits(cand: str, gold: str) -> bool:
    """A provision hits a gold provision if it is the gold one, part of
    it, or an ancestor whose text contains it."""
    return cand == gold or cand.startswith(gold + "/") or \
        gold.startswith(cand + "/")
