"""Traces across agents and people (Chapter 60).

A span is one timed step: a model call, a tool call, a rule run, or a
person's review. Spans share a trace id per return and point at their
parent, so the whole life of a return can be rebuilt from its spans.
Context travels between services in the W3C Trace Context
'traceparent' header: version-traceid-parentid-flags, lower-case hex.
Attribute names for model calls follow the OpenTelemetry GenAI
semantic conventions (development status); message content is opt-in
there and is never put on Levy's spans: a span carries a reference to
the ledger row, whose text is stored under retention rules.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

TP = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")
CONTENT_KEYS = ("gen_ai.input.messages", "gen_ai.output.messages",
                "gen_ai.system_instructions")


def _id(seed: str, n: int) -> str:
    return hashlib.sha256(seed.encode()).hexdigest()[:n]


def traceparent(trace_id: str, span_id: str, sampled=True) -> str:
    return f"00-{trace_id}-{span_id}-{'01' if sampled else '00'}"


def parse_traceparent(h: str):
    m = TP.match(h.strip())
    if not m or set(m.group(1)) == {"0"} or set(m.group(2)) == {"0"}:
        raise ValueError("invalid traceparent")
    return m.group(1), m.group(2), m.group(3) == "01"


@dataclass
class Span:
    trace_id: str
    span_id: str
    parent_id: Optional[str]
    name: str
    start: float
    end: float
    attrs: Dict[str, object] = field(default_factory=dict)
    status: str = "ok"

    def to_json(self) -> str:
        return json.dumps(self.__dict__, sort_keys=True,
                          separators=(",", ":"))


class Tracer:
    """Deterministic ids (from a seed) so experiments are repeatable."""

    def __init__(self):
        self.spans: List[Span] = []
        self._n = 0

    def span(self, trace_id, parent_id, name, start, end, status="ok",
             **attrs) -> Span:
        for k in CONTENT_KEYS:
            if k in attrs:
                raise ValueError(f"content attribute {k} not allowed")
        self._n += 1
        s = Span(trace_id, _id(f"{trace_id}:{self._n}", 16), parent_id,
                 name, start, end, attrs, status)
        self.spans.append(s)
        return s

    def new_trace(self, key: str) -> str:
        return _id("trace:" + key, 32)


def critical_path(spans: List[Span], root_id: str):
    """The chain of child spans that determines when the root ended:
    from the root, repeatedly take the child that ended last."""
    kids: Dict[str, List[Span]] = {}
    by = {s.span_id: s for s in spans}
    for s in spans:
        if s.parent_id:
            kids.setdefault(s.parent_id, []).append(s)
    path, cur = [], by[root_id]
    while kids.get(cur.span_id):
        cur = max(kids[cur.span_id], key=lambda s: s.end)
        path.append(cur)
    return path


def waits(spans: List[Span], parent_id: str):
    """Gaps between consecutive children of a span: time when nothing
    traced was happening, which is time the return spent waiting."""
    ch = sorted((s for s in spans if s.parent_id == parent_id),
                key=lambda s: s.start)
    out, t = [], None
    for s in ch:
        if t is not None and s.start > t:
            out.append((t, s.start, s.name))
        t = s.end if t is None else max(t, s.end)
    return out
