"""Attack trees with controls (Chapter 44).

An attack tree (Schneier, 1999) decomposes an attacker's goal into AND
and OR sub-goals down to leaf steps. Here each leaf may be blocked by
named controls. The code answers the questions a review asks:

- is the goal still reachable with the controls in place?
- which sets of leaves reach it (paths)?
- which minimal sets of controls would cut every path?
- what is the easiest open path, by the team's own difficulty ratings
  (1 = trivial ... 5 = hard; ratings are judgements, not measurements)?
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations, product
from typing import FrozenSet, List, Optional, Set


@dataclass
class Node:
    name: str
    kind: str = "leaf"              # leaf | and | or
    children: List["Node"] = field(default_factory=list)
    difficulty: int = 1             # leaves only
    blocked_by: FrozenSet[str] = frozenset()


def leaf(name, difficulty=1, blocked_by=()):
    return Node(name, "leaf", [], difficulty, frozenset(blocked_by))


def AND(name, *kids):
    return Node(name, "and", list(kids))


def OR(name, *kids):
    return Node(name, "or", list(kids))


def paths(n: Node) -> List[FrozenSet[str]]:
    """Minimal sets of leaf names that achieve the node."""
    if n.kind == "leaf":
        return [frozenset([n.name])]
    if n.kind == "or":
        out = [p for c in n.children for p in paths(c)]
    else:
        out = [frozenset().union(*combo)
               for combo in product(*(paths(c) for c in n.children))]
    out = list(set(out))
    return [p for p in out if not any(q < p for q in out)]


def leaves(n: Node) -> List[Node]:
    if n.kind == "leaf":
        return [n]
    return [x for c in n.children for x in leaves(c)]


def open_paths(root: Node, controls: Set[str]) -> List[FrozenSet[str]]:
    lv = {x.name: x for x in leaves(root)}
    return [p for p in paths(root)
            if not any(lv[s].blocked_by & controls for s in p)]


def easiest(root: Node, controls: Set[str]
            ) -> Optional[tuple]:
    """Open path with the lowest maximum leaf difficulty (an attacker
    is limited by the hardest step), ties broken by total."""
    lv = {x.name: x for x in leaves(root)}
    ps = open_paths(root, controls)
    if not ps:
        return None
    key = [(max(lv[s].difficulty for s in p),
            sum(lv[s].difficulty for s in p), sorted(p)) for p in ps]
    return min(key)


def min_cuts(root: Node, candidates: Set[str], extra: Set[str] = frozenset(),
             max_size: int = 3) -> List[FrozenSet[str]]:
    """Smallest sets of candidate controls that, added to `extra`,
    leave no open path."""
    found: List[FrozenSet[str]] = []
    for k in range(0, max_size + 1):
        for combo in combinations(sorted(candidates), k):
            s = frozenset(combo)
            if any(f <= s for f in found):
                continue
            if not open_paths(root, set(extra) | s):
                found.append(s)
        if found:
            return found
    return found
