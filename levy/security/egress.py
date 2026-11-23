"""Egress recording and scanning (Chapter 45).

record() captures the body of every request Levy sends to the model
provider through levy.llm.xai_tools, so the firm can measure what
actually left, request by request, instead of what the design says
should leave. scan() reports what a body contains: identifiers found
by the version 2 detector, values from the client record (names), the
firm's client file numbers, and dollar amounts.
"""
from __future__ import annotations

import contextlib
import json
import re
from collections import Counter
from typing import Dict, Iterable, List, Optional

from levy.llm import xai_tools
from levy.security import pii

FILE_NO = re.compile(r"\bAG-\d{3}\b")
AMOUNT = re.compile(r"(?<![\w.])\d{3,7}(?![\w.])|\$\s?\d[\d,]*")


@contextlib.contextmanager
def record():
    """Yields a list that fills with request bodies as they are sent
    (or replayed from the cache, which sends the same body)."""
    bodies: List[dict] = []
    orig = xai_tools._post

    def post(body):
        bodies.append(json.loads(json.dumps(body)))
        return orig(body)
    xai_tools._post = post
    try:
        yield bodies
    finally:
        xai_tools._post = orig


def text_of(body: dict) -> str:
    parts = []
    for m in body.get("messages", []):
        c = m.get("content")
        if isinstance(c, str):
            parts.append(c)
        for tc in m.get("tool_calls") or []:
            parts.append(tc["function"].get("arguments", ""))
    return "\n".join(parts)


def scan(body: dict, names: Iterable[str] = ()) -> Dict[str, int]:
    t = text_of(body)
    c: Counter = Counter(s.kind for s in pii.detect_v2(t))
    c["FILE_NO"] = len(FILE_NO.findall(t))
    c["NAME"] = sum(len(re.findall(r"\b" + re.escape(n) + r"\b", t))
                    for n in names if n)
    return {k: v for k, v in c.items() if v}


def summarise(rows: List[Dict[str, int]]) -> Dict[str, int]:
    """Requests containing each kind at least once."""
    out: Counter = Counter()
    for r in rows:
        for k in r:
            out[k] += 1
    out["requests"] = len(rows)
    return dict(out)
