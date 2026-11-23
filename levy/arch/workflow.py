"""An explicit state machine for a return, with a durable journal.

States and transitions are data. Each transition names the effect it has,
the guard that must hold, and who may trigger it. Every transition is written
to an append-only journal with an idempotency key before it takes effect, so a
crashed run resumes where it stopped and a retried step never happens twice.
"""
from __future__ import annotations

import json
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional

from levy.agents.autonomy import Effect

STATES = ["intake", "ready", "prepared", "reviewed", "client_approved", "filed", "accepted",
          "rejected", "on_hold"]


@dataclass(frozen=True)
class Transition:
    name: str
    src: str
    dst: str
    effect: Effect
    actor: str                 # "agent" or "person"
    guard: str                 # name of a guard in GUARDS


def _has(*keys):
    return lambda ctx: all(ctx.get(k) for k in keys)


GUARDS: Dict[str, Callable[[dict], bool]] = {
    "facts_complete": lambda ctx: not ctx.get("missing"),
    "engine_ran": _has("engine_run_id"),
    "review_signed": _has("reviewer"),
    "form_8879_signed": _has("form_8879"),
    "ack_received": _has("ack_id"),
    "reason_given": _has("reason"),
    "reject_code": _has("reject_code"),
    "always": lambda ctx: True,
}

RETURN_FLOW = [
    Transition("readiness_check", "intake", "ready", Effect.READ, "agent", "facts_complete"),
    Transition("prepare", "ready", "prepared", Effect.DRAFT, "agent", "engine_ran"),
    Transition("review", "prepared", "reviewed", Effect.DRAFT, "person", "review_signed"),
    Transition("client_signs", "reviewed", "client_approved", Effect.COMMUNICATE, "person", "form_8879_signed"),
    Transition("transmit", "client_approved", "filed", Effect.FILE, "person", "always"),
    Transition("acknowledge", "filed", "accepted", Effect.READ, "agent", "ack_received"),
    Transition("reject", "filed", "rejected", Effect.READ, "agent", "reject_code"),
    Transition("fix_reject", "rejected", "prepared", Effect.DRAFT, "agent", "engine_ran"),
    Transition("reopen", "reviewed", "ready", Effect.DRAFT, "person", "reason_given"),
    Transition("reopen_signed", "client_approved", "ready", Effect.DRAFT, "person", "reason_given"),
    Transition("hold", "intake", "on_hold", Effect.DRAFT, "person", "always"),
    Transition("resume", "on_hold", "intake", Effect.DRAFT, "person", "always"),
]


class WorkflowError(Exception):
    pass


@dataclass
class Workflow:
    case_id: str
    journal: Path
    flow: List[Transition] = field(default_factory=lambda: list(RETURN_FLOW))
    state: str = "intake"
    done_keys: set = field(default_factory=set)

    def __post_init__(self):
        if self.journal.exists():                    # resume
            for line in self.journal.read_text().splitlines():
                e = json.loads(line)
                if e["case"] == self.case_id:
                    self.state = e["dst"]
                    self.done_keys.add(e["key"])

    def allowed(self) -> List[str]:
        return [t.name for t in self.flow if t.src == self.state]

    def fire(self, name: str, ctx: dict, actor: str, key: str,
             by: Optional[str] = None, at: Optional[str] = None) -> str:
        """Apply transition `name`. `key` makes the step idempotent; `at` is the
        ISO time recorded in the journal (now, if omitted)."""
        if key in self.done_keys:
            return self.state                        # already done: no repeat
        ts = [t for t in self.flow if t.name == name and t.src == self.state]
        if not ts:
            raise WorkflowError(f"{name} not allowed from {self.state}")
        t = ts[0]
        if t.actor == "person" and actor != "person":
            raise WorkflowError(f"{name} needs a person")
        if t.actor == "person" and not by:
            raise WorkflowError(f"{name} needs a named person")
        if not GUARDS[t.guard](ctx):
            raise WorkflowError(f"{name}: guard {t.guard} failed")
        entry = dict(case=self.case_id, key=key, name=name, src=t.src, dst=t.dst,
                     effect=t.effect.value, actor=actor, by=by,
                     at=at or datetime.now().isoformat(timespec="minutes"))
        with self.journal.open("a") as f:            # write ahead, then change state
            f.write(json.dumps(entry) + "\n")
        self.state = t.dst
        self.done_keys.add(key)
        return self.state
