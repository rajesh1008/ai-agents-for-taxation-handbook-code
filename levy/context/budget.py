"""Fit a packet to a token budget.

Required sections always go in; if they alone exceed the budget, assembly
fails loudly instead of truncating the rulebook or the task. Optional
sections are added by priority, then by fewest tokens, until the budget is
spent. Every section left out is named in packet.dropped, so the agent (and
the reviewer) can see what the model did not see.
"""
from __future__ import annotations

from typing import List

from .packet import Packet, Section


class BudgetError(Exception):
    pass


def assemble(client_id: str, tax_year: int, sections: List[Section], budget: int) -> Packet:
    req = [s for s in sections if s.required]
    opt = sorted((s for s in sections if not s.required), key=lambda s: (-s.priority, s.tokens, s.title))
    used = sum(s.tokens for s in req)
    if used > budget:
        raise BudgetError(f"required sections need {used} tokens; budget is {budget}")
    p = Packet(client_id, tax_year, list(req))
    for s in opt:
        if used + s.tokens <= budget:
            p.sections.append(s)
            used += s.tokens
        else:
            p.dropped.append(f"{s.kind}: {s.title} ({s.tokens} tokens)")
    return p
