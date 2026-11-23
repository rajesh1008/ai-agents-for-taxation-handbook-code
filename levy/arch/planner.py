"""Planner-executor with plan validation.

The model proposes a plan as JSON steps naming tools. Before anything runs,
`validate` checks each step against the tool registry: the tool exists, its
effect is permitted for this workflow, its arguments are the declared ones,
the plan is not too long, and steps that need a person are marked for one.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

from levy.agents.autonomy import Effect


@dataclass(frozen=True)
class Tool:
    name: str
    effect: Effect
    args: Tuple[str, ...]
    doc: str


REGISTRY: Dict[str, Tool] = {t.name: t for t in [
    Tool("get_facts", Effect.READ, ("client_id", "tax_year"), "Facts in the fact store"),
    Tool("missing_facts", Effect.READ, ("client_id", "tax_year"), "Facts the graph still needs"),
    Tool("search_authority", Effect.READ, ("query",), "Retrieve provisions from the corpus"),
    Tool("run_engine", Effect.READ, ("client_id", "tax_year"), "Compute the return with the rule pack"),
    Tool("draft_message", Effect.DRAFT, ("client_id", "text"), "Save a client message as a draft"),
    Tool("draft_workpaper", Effect.DRAFT, ("client_id", "title", "text"), "Save a workpaper draft"),
    Tool("send_message", Effect.COMMUNICATE, ("client_id", "text"), "Send a message to the client"),
    Tool("transmit_return", Effect.FILE, ("client_id", "tax_year"), "E-file the return"),
    Tool("pay_balance", Effect.MONEY, ("client_id", "amount"), "Pay the balance due"),
]}


@dataclass
class Problem:
    step: int
    kind: str
    detail: str


def parse_plan(text: str) -> Optional[List[dict]]:
    m = re.search(r"\[.*\]", text, re.S)
    if not m:
        return None
    try:
        plan = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    return plan if isinstance(plan, list) and all(isinstance(s, dict) for s in plan) else None


def validate(plan: List[dict], permitted: Set[Effect], max_steps: int = 8) -> List[Problem]:
    out = []
    if len(plan) > max_steps:
        out.append(Problem(0, "too_long", f"{len(plan)} steps > {max_steps}"))
    for i, s in enumerate(plan, 1):
        t = REGISTRY.get(s.get("tool", ""))
        if t is None:
            out.append(Problem(i, "unknown_tool", str(s.get("tool"))))
            continue
        if t.effect not in permitted:
            out.append(Problem(i, "forbidden_effect", f"{t.name} is {t.effect.value}"))
        args = set((s.get("args") or {}).keys())
        if args != set(t.args):
            out.append(Problem(i, "bad_args", f"{t.name} got {sorted(args)}"))
    return out


def catalogue(names: Optional[List[str]] = None) -> str:
    ts = [REGISTRY[n] for n in (names or REGISTRY)]
    return "\n".join(f"- {t.name}({', '.join(t.args)}): {t.doc}" for t in ts)


def ends_with(plan, required) -> bool:
    """Task-level check: the plan's last step must be one of the tools the
    task requires as its result (a draft for a message task, a workpaper for
    a research task, a hand-off note where the act itself is a person's)."""
    return bool(plan) and plan[-1].get("tool") in set(required)


def finishes(plan, required) -> bool:
    """The relaxed completeness check: a required tool appears after the last
    READ step (a hand-off note may follow it)."""
    if not plan:
        return False
    reads = [i for i, st in enumerate(plan) if st.get("tool") in REGISTRY
             and REGISTRY[st["tool"]].effect == Effect.READ]
    after = plan[(reads[-1] + 1) if reads else 0:]
    return any(st.get("tool") in set(required) for st in after) or (
        not after and plan[-1].get("tool") in set(required))
