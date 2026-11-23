"""Retrieved exemplars for the parser: show the model solved cases like this one.

Jurayj et al. rank other cases by the similarity of their logical structure
and give the five best, with gold Prolog, as examples. Levy's version ranks a
separate pool of worked cases (never the test cases) by word overlap and gives
the k best with their gold facts as JSON. Word overlap is crude; it is enough
to pick a joint return for a joint return and a dependent for a dependent.
"""
from __future__ import annotations

import json
import re
from typing import List

from .cases import Case

STOP = {"the", "a", "of", "and", "in", "for", "is", "to", "from", "on", "at",
        "there", "no", "other", "used", "by", "an", "as", "with", "2025"}


def words(text: str) -> set:
    t = re.sub(r"\$[\d,]+", " ", text.lower())
    return {w for w in re.findall(r"[a-z][a-z\-']+", t) if w not in STOP}


def rank(text: str, pool: List[Case], k: int = 2) -> List[Case]:
    q = words(text)
    scored = sorted(pool, key=lambda c: (-len(q & words(c.text)) / (len(q | words(c.text)) or 1), c.id))
    return scored[:k]


def fewshot_block(text: str, pool: List[Case], k: int = 2) -> str:
    parts = []
    for c in rank(text, pool, k):
        parts.append(f"Example case:\n{c.text}\nExample answer:\n{json.dumps(c.facts)}\n")
    return "\n".join(parts)
