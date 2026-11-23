"""Timers for the people's steps of the return workflow.

A state machine waits for people: a reviewer, a client's signature, an
acknowledgement from the IRS. Each waiting state has a service level in the
firm's policy. When a case has waited longer, the timer proposes an action,
always a draft or an alert to a named role. A timer never fires a transition."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List


@dataclass(frozen=True)
class SLA:
    state: str
    within: timedelta
    action: str          # what the timer proposes
    to: str              # the role it goes to


ASHGROVE_SLAS: Dict[str, SLA] = {
    "prepared": SLA("prepared", timedelta(days=2), "alert: review overdue", "review lead"),
    "reviewed": SLA("reviewed", timedelta(days=7), "draft: signature reminder to client", "preparer"),
    "filed": SLA("filed", timedelta(days=2), "alert: query acknowledgement status", "e-file desk"),
    "rejected": SLA("rejected", timedelta(days=1), "alert: reject not yet fixed", "preparer"),
    "on_hold": SLA("on_hold", timedelta(days=14), "alert: case on hold", "partner"),
}


@dataclass
class Overdue:
    case: str
    state: str
    since: str
    waited_days: float
    action: str
    to: str


def last_states(journal: Path) -> Dict[str, dict]:
    last = {}
    for line in journal.read_text().splitlines():
        e = json.loads(line)
        last[e["case"]] = e
    return last


def overdue(journal: Path, now: datetime, slas: Dict[str, SLA] = ASHGROVE_SLAS) -> List[Overdue]:
    out = []
    for case, e in sorted(last_states(journal).items()):
        sla = slas.get(e["dst"])
        if not sla or "at" not in e:
            continue
        since = datetime.fromisoformat(e["at"])
        if now - since > sla.within:
            out.append(Overdue(case, e["dst"], e["at"], round((now - since).total_seconds() / 86400, 1),
                               sla.action, sla.to))
    return out
