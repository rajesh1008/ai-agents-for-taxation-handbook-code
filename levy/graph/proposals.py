"""Edges proposed by software, accepted by people.

A proposer reads instruction text and suggests FLOWS_TO edges with the
sentence that suggested them. Nothing enters the graph until a named
reviewer accepts the proposal; the accepted edge's source records the
document, the sentence and the reviewer. A model can be a proposer
too (it returns the same Proposal objects); the acceptance step is the
same either way.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from .graph import TaxGraph

_SCHED = re.compile(
    r"Schedule\s+([0-9A-Z]{1,2})\s*\(Form\s+1040\)\s*,?\s*line\s+"
    r"(\d+[a-z]?)", re.I)
_FORM = re.compile(
    r"Form\s+(\d{4})(?:\s+or\s+\d{4}-SR)?\s*,?\s*line\s+(\d+[a-z]?)", re.I)


@dataclass(frozen=True)
class Proposal:
    src: str
    rel: str
    dst: str
    evidence: str           # the sentence that suggested the edge
    document: str           # where the sentence came from
    proposer: str = "pattern"


@dataclass
class ReviewLog:
    accepted: list = field(default_factory=list)
    rejected: list = field(default_factory=list)


def _sentences(text: str):
    text = re.sub(r"\s+", " ", text)
    return [s.strip() for s in re.split(r"(?<=[.;])\s+", text) if s.strip()]


def propose_flows(src_line: str, text: str, document: str):
    """Suggest FLOWS_TO edges from src_line to every 1040-family line
    the text tells the reader to report on."""
    out, seen = [], set()
    for s in _sentences(text):
        hits = [f"Sch{m.group(1).upper()}:{m.group(2)}"
                for m in _SCHED.finditer(s)]
        hits += [f"{m.group(1)}:{m.group(2)}" for m in _FORM.finditer(s)]
        for dst in hits:
            if dst not in seen:
                seen.add(dst)
                out.append(Proposal(src_line, "FLOWS_TO", dst, s, document))
    return out


def accept(tg: TaxGraph, p: Proposal, reviewer: str, log: ReviewLog,
           on: date | None = None) -> None:
    """Add the proposed edge with a source naming the reviewer."""
    if not reviewer:
        raise ValueError("a proposal needs a named reviewer")
    on = on or date.today()
    for lid in (p.src, p.dst):
        if lid not in tg.g:
            form = lid.split(":")[0] + ":2025"
            tg.add_node(lid, "Line", form=form)
            if form in tg.g:
                tg.add_edge(form, "HAS_LINE", lid, source=p.document)
    tg.add_edge(p.src, p.rel, p.dst,
                source=f"{p.document}: \"{p.evidence}\" "
                       f"(proposed by {p.proposer}; accepted by "
                       f"{reviewer}, {on.isoformat()})")
    log.accepted.append((p, reviewer, on))


def reject(p: Proposal, reviewer: str, reason: str, log: ReviewLog):
    log.rejected.append((p, reviewer, reason))
