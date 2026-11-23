"""Seal a line map at preparation time; verify it at review.

The engine's caller seals the line map it produced together with a digest
of the facts it ran on. Review recomputes nothing: it checks that the
lines it received are byte-for-byte the lines the engine sealed. A hand
override after the engine (a keyed tax line, a typed credit) breaks the
seal and raises a BLOCK.
"""
from __future__ import annotations
import hashlib
import json
from typing import Dict, Optional

from .diagnostics import Flag, Severity


def _canon(lines: Dict[str, object]) -> str:
    return json.dumps({k: str(v) for k, v in sorted(lines.items())},
                      separators=(",", ":"))


def seal(lines: Dict[str, object], facts_digest: str) -> str:
    """sha256 over the facts digest and the canonical line map."""
    h = hashlib.sha256()
    h.update(facts_digest.encode())
    h.update(_canon(lines).encode())
    return h.hexdigest()


def facts_digest(facts: object) -> str:
    """A stable digest of the facts object's repr (dataclasses are fine)."""
    return hashlib.sha256(repr(facts).encode()).hexdigest()


def verify_seal(lines: Dict[str, object], facts_dig: str,
                expected: str) -> Optional[Flag]:
    if seal(lines, facts_dig) == expected:
        return None
    return Flag("LINES_ALTERED", Severity.BLOCK,
                "line map differs from the sealed engine run; return to "
                "preparation", "(line map)")
