"""Invariants a tax graph must satisfy before anyone queries it.

Run after every build; a failure blocks the release of the graph the
way a failing test blocks a release of code.
"""
from __future__ import annotations

import networkx as nx

from .graph import TaxGraph


def flow_cycles(tg: TaxGraph):
    """Amounts cannot flow in a circle; a cycle means a mistyped edge."""
    h = nx.DiGraph([(s, d) for s, d, x in tg.g.edges(data=True)
                    if x["rel"] == "FLOWS_TO"])
    try:
        return [list(c) for c in [nx.find_cycle(h)]]
    except nx.NetworkXNoCycle:
        return []


def terminal_lines(tg: TaxGraph):
    """Lines that flow nowhere. On a complete map these are the return's
    own totals; anything else is a flow somebody has not written yet."""
    return sorted(n for n in tg.nodes("Line")
                  if not any(True for _ in tg.out(n, {"FLOWS_TO"})))


def authority_without_text(tg: TaxGraph, provs):
    """GOVERNED_BY / LIMITED_BY targets that the statute does not contain:
    a typo in the map, or a provision renumbered since it was written."""
    bad = []
    for s, d, x in tg.g.edges(data=True):
        if x["rel"] in ("GOVERNED_BY", "LIMITED_BY") and d not in provs:
            bad.append((s, x["rel"], d))
    return bad


def lines_without_authority(tg: TaxGraph):
    """Lines no path connects to a provision, downstream included."""
    out = []
    for n in tg.nodes("Line"):
        reach = tg.walk(n, {"FLOWS_TO"}, max_hops=12)
        if not any(True for m in reach for _ in tg.out(m, {"GOVERNED_BY", "LIMITED_BY"})):
            out.append(n)
    return sorted(out)


def report(tg: TaxGraph, provs=None):
    r = {"flow cycles": flow_cycles(tg), "terminal lines": terminal_lines(tg),
         "lines without authority": lines_without_authority(tg)}
    if provs is not None:
        r["authority without text"] = authority_without_text(tg, provs)
    return r
