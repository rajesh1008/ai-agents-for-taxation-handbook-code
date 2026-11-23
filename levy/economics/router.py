"""Cascades: try the cheapest step that can be checked, escalate on a
failed check (Chapter 56).

A step returns (answer, ok, usd). The cascade stops at the first step
whose check passes; the last step is usually a person. The check must
be independent of the step it judges: a parser's output is checked by
arithmetic and required fields, a model's by the same checks.
"""
from dataclasses import dataclass
from typing import Callable


@dataclass
class Step:
    name: str
    run: Callable      # item -> (answer, usd)
    check: Callable    # (item, answer) -> bool


def cascade(item, steps):
    spent, path = 0.0, []
    for s in steps:
        ans, usd = s.run(item)
        spent += usd
        ok = s.check(item, ans)
        path.append((s.name, ok))
        if ok:
            return {"answer": ans, "by": s.name, "usd": spent, "path": path}
    return {"answer": None, "by": None, "usd": spent, "path": path}


def expected_cost(costs, pass_rates):
    """Expected cost per item for a cascade with step costs and the share
    of items each step's check accepts (conditional on reaching it)."""
    reach, total = 1.0, 0.0
    for c, p in zip(costs, pass_rates):
        total += reach * c
        reach *= 1 - p
    return total
