"""A typed property graph with provenance on every edge.

Built on networkx.MultiDiGraph. Nodes carry a type from the ontology;
edges carry a relation and a *source*: the instruction page, statute
text, engagement record or filing the edge was taken from. An edge
without a source is refused, because a path through the graph is
evidence in an answer and has to be checkable.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import networkx as nx

from .ontology import check_edge, check_node


@dataclass(frozen=True)
class Step:
    src: str
    rel: str
    dst: str
    source: str

    def __str__(self):
        return f"{self.src} -{self.rel}-> {self.dst}  [{self.source}]"


class TaxGraph:
    def __init__(self):
        self.g = nx.MultiDiGraph()

    # building -----------------------------------------------------------
    def add_node(self, nid: str, ntype: str, **attrs) -> str:
        check_node(ntype)
        if nid in self.g and self.g.nodes[nid]["type"] != ntype:
            raise ValueError(f"{nid} already exists as "
                             f"{self.g.nodes[nid]['type']}")
        self.g.add_node(nid, type=ntype, **attrs)
        return nid

    def add_edge(self, src: str, rel: str, dst: str, source: str,
                 **attrs) -> None:
        if not source:
            raise ValueError(f"edge {src} {rel} {dst} has no source")
        for n in (src, dst):
            if n not in self.g:
                raise KeyError(f"node {n} not in graph")
        check_edge(rel, self.type(src), self.type(dst))
        for _, d, data in self.g.out_edges(src, data=True):
            if d == dst and data["rel"] == rel:
                return                                  # idempotent
        self.g.add_edge(src, dst, rel=rel, source=source, **attrs)

    # reading ------------------------------------------------------------
    def type(self, nid: str) -> str:
        return self.g.nodes[nid]["type"]

    def nodes(self, ntype: str | None = None):
        return [n for n, d in self.g.nodes(data=True)
                if ntype is None or d["type"] == ntype]

    def out(self, nid: str, rels=None):
        """Steps leaving nid, optionally restricted to some relations."""
        for _, d, data in self.g.out_edges(nid, data=True):
            if rels is None or data["rel"] in rels:
                yield Step(nid, data["rel"], d, data["source"])

    def into(self, nid: str, rels=None):
        for s, _, data in self.g.in_edges(nid, data=True):
            if rels is None or data["rel"] in rels:
                yield Step(s, data["rel"], nid, data["source"])

    def walk(self, start: str, rels, max_hops: int = 6):
        """Breadth-first walk from start along the given relations.
        Returns {node: path of Steps from start} for every node reached."""
        paths = {start: []}
        q = deque([start])
        while q:
            n = q.popleft()
            if len(paths[n]) >= max_hops:
                continue
            for st in self.out(n, rels):
                if st.dst not in paths:
                    paths[st.dst] = paths[n] + [st]
                    q.append(st.dst)
        return paths

    def descendants(self, pid: str):
        """Provision nodes below pid in the statute's hierarchy."""
        if not hasattr(self, "_kids"):
            self._kids = {}
            for n, d in self.g.nodes(data=True):
                if d["type"] == "Provision" and n.count("/") > 2:
                    self._kids.setdefault(n.rsplit("/", 1)[0], []).append(n)
        out, stack = [], list(self._kids.get(pid, []))
        while stack:
            n = stack.pop()
            out.append(n)
            stack.extend(self._kids.get(n, []))
        return out

    def stats(self):
        by_type, by_rel = {}, {}
        for _, d in self.g.nodes(data=True):
            by_type[d["type"]] = by_type.get(d["type"], 0) + 1
        for _, _, d in self.g.edges(data=True):
            by_rel[d["rel"]] = by_rel.get(d["rel"], 0) + 1
        return {"nodes": self.g.number_of_nodes(),
                "edges": self.g.number_of_edges(),
                "by_type": dict(sorted(by_type.items())),
                "by_relation": dict(sorted(by_rel.items()))}
