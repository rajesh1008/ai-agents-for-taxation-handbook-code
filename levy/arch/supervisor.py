"""A supervisor that routes tasks to specialists, each with its own tools.

Routing is a table, not a model decision, for the task types the firm knows;
a model classifies only free-text requests, and an unknown type goes to a
person. Each specialist sees only its own tools, so a research specialist
cannot send a message even if a document tells it to.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from levy.agents.autonomy import Effect
from .planner import REGISTRY


@dataclass(frozen=True)
class Specialist:
    name: str
    tools: tuple

    def effects(self):
        return {REGISTRY[t].effect for t in self.tools}


SPECIALISTS: Dict[str, Specialist] = {
    "intake": Specialist("intake", ("get_facts", "missing_facts", "draft_message")),
    "preparer": Specialist("preparer", ("get_facts", "run_engine", "draft_workpaper")),
    "research": Specialist("research", ("search_authority", "draft_workpaper")),
    "messages": Specialist("messages", ("get_facts", "draft_message")),
}
ROUTES = {"missing_items": "intake", "compute_return": "preparer", "research_question": "research",
          "client_reply": "messages"}


def route(task_type: str) -> Optional[Specialist]:
    name = ROUTES.get(task_type)
    return SPECIALISTS.get(name) if name else None


def can(spec: Specialist, tool: str) -> bool:
    return tool in spec.tools and REGISTRY[tool].effect not in {Effect.COMMUNICATE, Effect.FILE, Effect.MONEY}
