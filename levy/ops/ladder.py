"""The degradation ladder (Chapter 59).

Each rung names a route and the stages it may serve. choose() returns
the first rung, from the top, whose route's breaker allows a call and
which may serve the stage; if none, the stage is held (safe mode) and
the work waits for people or for recovery. Approvals come from the
gold-set runs of Chapters 56 to 58: grok-4.3 at effort 'none' for
extraction and letters, grok-4.7 on the US endpoint for extraction, the
local model only to propose figures a person confirms.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Rung:
    level: int
    name: str
    route: str          # breaker key; 'people' and 'code' never fail
    stages: frozenset


LADDER = (
    Rung(0, "normal: grok-4.20, global", "global",
         frozenset({"extract", "note", "review", "letter"})),
    Rung(1, "alternate: grok-4.3 none, global", "global:g43",
         frozenset({"extract", "letter"})),
    Rung(2, "US endpoint: grok-4.7 low", "us",
         frozenset({"extract"})),
    Rung(3, "local: qwen2.5 7B proposes, person confirms", "local",
         frozenset({"extract"})),
    Rung(4, "parser, then person keys", "people",
         frozenset({"extract"})),
)
HOLD = Rung(5, "safe mode: hold for people or recovery", "people",
            frozenset({"note", "review", "letter"}))


def choose(stage, breakers, t, ladder=LADDER, allowed=None):
    """allowed: the client's permitted routes (None = all). A route the
    client may not use is skipped exactly like an open breaker."""
    for r in ladder:
        if stage not in r.stages:
            continue
        if allowed is not None and r.route not in allowed \
                and r.route != "people":
            continue
        b = breakers.get(r.route)
        if b is None or b.allow(t):
            return r
    return HOLD
