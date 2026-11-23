"""Filters applied after retrieval: which jurisdiction, and which version.

Retrieval finds a provision by its words. Whether those words govern the
question is decided by the version store (Chapter 14): the tax year
picks the version, the knowledge date rules out law not yet enacted.
A release point holds one text per provision, the current one, so a
question about an earlier year must be answered from the store.
"""
from __future__ import annotations

from datetime import date

from levy.corpus.versions import NoVersion

PREFIX = {"US": "us/", "IN": "in/"}


def jurisdiction(hits, chunks, j: str):
    """Keep hits whose provision belongs to jurisdiction j ('US', 'IN')."""
    p = PREFIX[j]
    return [(i, s) for i, s in hits
            if chunks[i].id.startswith(p) or chunks[i].kind == "publication"
            and j == "US"]


def governing(store, pid: str, year: int, known: date):
    """The texts of pid and its descendants that govern taxable years
    beginning in `year`, as known on `known`, with the enacting acts.
    Returns ([], set()) when the store holds no version for pid; the
    caller must then say the version is unverified, never assume the
    current text applies."""
    parts, by = [], set()
    for cid in sorted(store._by_cite):
        if cid == pid or cid.startswith(pid + "/"):
            try:
                v = store.governing(cid, date(year, 1, 1), known).version
            except NoVersion:
                continue
            if v.cite_id == cid:
                parts.append(v.text)
                by.add(v.enacted_by)
    return parts, by
