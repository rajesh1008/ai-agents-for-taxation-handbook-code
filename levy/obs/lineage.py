"""Lineage: document -> fact -> line -> authority (Chapter 60).

A directed graph with four kinds of node. Edges point downstream:
a document yields facts, facts feed lines, lines feed other lines, and
lines rest on authorities. Two queries matter in practice:
  downstream(node)  everything that changes if this node changes
                    (a corrected 1099 arrives)
  upstream(node)    everything a figure came from (a notice asks where
                    line 7 came from)
Edges can be declared by hand or discovered by perturbation: change one
fact, recompute, and record which lines moved. Perturbation finds the
dependencies that are live at the household's own figures; a fact that
matters only past a threshold the household isn't near won't show.
"""
from __future__ import annotations

from collections import defaultdict, deque
from typing import Callable, Dict, Iterable, Set, Tuple

KINDS = ("document", "fact", "line", "authority", "artefact")


class Lineage:
    def __init__(self):
        self.kind: Dict[str, str] = {}
        self.down: Dict[str, Set[str]] = defaultdict(set)
        self.up: Dict[str, Set[str]] = defaultdict(set)

    def node(self, name: str, kind: str):
        if kind not in KINDS:
            raise ValueError(kind)
        self.kind[name] = kind

    def edge(self, a: str, b: str):
        for n in (a, b):
            if n not in self.kind:
                raise KeyError(n)
        self.down[a].add(b)
        self.up[b].add(a)

    def _walk(self, start: str, nxt) -> Set[str]:
        seen, q = set(), deque([start])
        while q:
            for m in nxt[q.popleft()]:
                if m not in seen:
                    seen.add(m)
                    q.append(m)
        return seen

    def downstream(self, n: str) -> Set[str]:
        return self._walk(n, self.down)

    def upstream(self, n: str) -> Set[str]:
        return self._walk(n, self.up)

    def orphans(self, kind="line") -> Set[str]:
        """Nodes of a kind with no document anywhere upstream."""
        return {n for n, k in self.kind.items() if k == kind and not any(
            self.kind[u] == "document" for u in self.upstream(n))}

    def unsupported(self) -> Set[str]:
        """Lines with no authority attached."""
        return {n for n, k in self.kind.items() if k == "line" and not any(
            self.kind[d] == "authority" for d in self.down[n])}


def perturb_edges(base: Dict[str, object],
                  variants: Iterable[Tuple[str, Callable[[], Dict]]]
                  ) -> Dict[str, Set[str]]:
    """For each (fact, recompute) pair, the lines whose value differs
    from the base line map."""
    out = {}
    for fact, fn in variants:
        new = fn()
        out[fact] = {k for k in set(base) | set(new)
                     if base.get(k) != new.get(k)}
    return out
