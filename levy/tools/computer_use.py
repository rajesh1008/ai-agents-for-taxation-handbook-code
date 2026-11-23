"""A policy for computer-use agents on desktop tax software, used only where
no API exists. Every proposed action is checked before it is executed: the
window must be on the allowlist, the target must not be a filing, payment or
deletion control, typing is limited to fields the task names, and every
action is logged with a screenshot reference."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional

FORBIDDEN_TARGETS = re.compile(r"\b(transmit|e-?file|submit|send to irs|pay|payment|delete|remove|"
                               r"sign|authori[sz]e|release)\b", re.I)


@dataclass
class Action:
    kind: str                   # "click", "type", "read", "scroll", "key"
    window: str
    target: str = ""            # control label as read from the accessibility tree
    text: str = ""
    screenshot: str = ""


@dataclass
class ComputerUsePolicy:
    windows: List[str]          # allowlisted window titles (prefix match)
    typable_fields: List[str]   # field labels the task may type into
    read_only: bool = True
    log: List[dict] = field(default_factory=list)

    def check(self, a: Action) -> Optional[str]:
        if not any(a.window.startswith(w) for w in self.windows):
            return f"window '{a.window}' is not on the allowlist"
        if not a.screenshot:
            return "no screenshot reference: every action must be reviewable"
        if a.kind in ("click", "key") and FORBIDDEN_TARGETS.search(a.target):
            return f"'{a.target}' is a filing, payment, signing or deletion control"
        if a.kind == "key" and a.target.lower() in ("enter", "return") and self.read_only:
            return "Enter may submit a form; not allowed in read-only mode"
        if a.kind == "type":
            if self.read_only:
                return "typing is not allowed in read-only mode"
            if a.target not in self.typable_fields:
                return f"field '{a.target}' is not named by the task"
        return None

    def run(self, a: Action) -> bool:
        why = self.check(a)
        self.log.append({"action": a.kind, "window": a.window, "target": a.target,
                         "screenshot": a.screenshot, "allowed": why is None, "why": why})
        return why is None
