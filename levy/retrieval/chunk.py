"""Chunking: by statutory structure, and a fixed-window baseline.

A structural chunk is the smallest provision whose whole text fits the
word budget, or, for a provision too long to fit, its own lead-in text
(chapeau) on its own. Every chunk starts with its heading path, so a
chunk about "(ii) $40,400" still says it is section 164(b)(7)(A).
The baseline cuts each section's text into overlapping windows of N
words, the way generic retrieval pipelines do.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from levy.retrieval.uslm import full_text, path_heading


@dataclass
class Chunk:
    id: str                 # provision id (structural) or section#window
    text: str               # heading path + body
    covers: tuple           # provision ids whose text is inside the chunk
    section: str
    kind: str = "statute"   # statute | publication | ...


def _descendants(provs, pid):
    out = [pid]
    for c in provs[pid].children:
        out += _descendants(provs, c)
    return out


def structural(provs, max_words: int = 300, sections=None):
    chunks = []
    secs = [p for p in provs.values() if p.level == "section"]
    if sections is not None:
        secs = [p for p in secs if p.id in sections]

    def emit(pid):
        body = full_text(provs, pid)
        if not body.strip():
            return
        if len(body.split()) <= max_words or not provs[pid].children:
            words = body.split()
            text = " ".join(words[:max_words * 2])
            chunks.append(Chunk(pid, path_heading(provs, pid) + "\n" + text,
                                tuple(_descendants(provs, pid)),
                                provs[pid].id.split("/")[2]))
            return
        lead = " ".join(x for x in (provs[pid].own_text, provs[pid].tail_text) if x)
        if lead:
            chunks.append(Chunk(pid, path_heading(provs, pid) + "\n" + lead,
                                (pid,), provs[pid].id.split("/")[2]))
        for c in provs[pid].children:
            emit(c)

    for s in secs:
        emit(s.id)
    return chunks


def _spans(provs, pid, out, pos):
    """Word spans of each provision's own text inside full_text order."""
    p = provs[pid]
    n = len(p.own_text.split()) if p.own_text else 0
    out.append((pos, pos + n, pid))
    pos += n
    for c in p.children:
        cp = provs[c]
        pos += len((f"({cp.num})" + (f" {cp.heading}" if cp.heading else "")).split())
        pos = _spans(provs, c, out, pos)
    if p.tail_text:
        n = len(p.tail_text.split())
        out.append((pos, pos + n, pid))
        pos += n
    return pos


def windows(provs, size: int = 200, overlap: int = 50, sections=None):
    chunks = []
    secs = [p for p in provs.values() if p.level == "section"]
    if sections is not None:
        secs = [p for p in secs if p.id in sections]
    for s in secs:
        words = full_text(provs, s.id).split()
        if not words:
            continue
        spans = []
        _spans(provs, s.id, spans, 0)
        step = size - overlap
        for i, start in enumerate(range(0, max(1, len(words) - overlap), step)):
            end = start + size
            cov = tuple(dict.fromkeys(pid for a, b, pid in spans
                                      if a < end and b > start))
            chunks.append(Chunk(f"{s.id}#w{i}",
                                f"Sec. {s.num} {s.heading}\n" +
                                " ".join(words[start:end]), cov or (s.id,),
                                s.id.split("/")[2]))
    return chunks
