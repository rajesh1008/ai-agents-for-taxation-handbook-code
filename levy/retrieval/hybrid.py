"""Hybrid retrieval: fuse lexical and dense rankings, then walk the
citation graph, then filter and weigh.

Reciprocal rank fusion (Cormack, Clarke and Buettcher, SIGIR 2009) adds
1 / (k + rank) across rankings; it needs no score calibration between
BM25 and cosine similarity, which live on different scales.
"""
from __future__ import annotations

from collections import defaultdict

from levy.corpus.cite import from_id
from levy.corpus.provisions import cross_refs


def rrf(rankings, k: int = 60, top: int = 50):
    s = defaultdict(float)
    for ranking in rankings:
        for r, (i, _score) in enumerate(ranking):
            s[i] += 1.0 / (k + r + 1)
    return sorted(s.items(), key=lambda x: -x[1])[:top]


class CitationGraph:
    """Edges from each provision to the provisions its text cites,
    absolute ("section 152(c)") and relative ("paragraph (6)"), plus
    defined-term edges inside a section: 164(b)(6) says "the applicable
    limitation amount" and never cites (7), whose heading is that term."""

    def __init__(self, provs, terms: bool = True):
        self.out = defaultdict(set)
        self.inn = defaultdict(set)
        self.term_edges = 0
        self.terms = defaultdict(set)      # the defined-term subset of out
        for pid, p in provs.items():
            text = " ".join(x for x in (p.own_text, p.tail_text) if x)
            if not text:
                continue
            try:
                refs = cross_refs(from_id(pid), text)
            except Exception:
                refs = []
            for r in set(refs) | set(p.refs):
                if r != pid and not r.startswith(pid + "/"):
                    self.out[pid].add(r)
                    self.inn[r].add(pid)
        if terms:
            self._add_terms(provs)

    def _add_terms(self, provs):
        by_sec = defaultdict(list)
        for pid, p in provs.items():
            by_sec[pid.split("/")[2]].append(p)
        for ps in by_sec.values():
            defs = {}
            for p in ps:
                h = p.heading.strip().rstrip(".").lower()
                if p.level != "section" and 2 <= len(h.split()) <= 6 and \
                        not h.startswith(("in general", "special rule", "definitions")):
                    defs[h] = p.id
            if not defs:
                continue
            for p in ps:
                text = " ".join(x for x in (p.own_text, p.tail_text) if x).lower()
                for term, target in defs.items():
                    if target != p.id and not target.startswith(p.id + "/") \
                            and term in text and target not in self.out[p.id]:
                        self.out[p.id].add(target)
                        self.inn[target].add(p.id)
                        self.terms[p.id].add(target)
                        self.term_edges += 1

    def neighbours(self, pid, provs, ordered: bool = False):
        """Provisions cited by pid or by any provision inside it. With
        ordered=True, a list: defined terms first, then references, each
        group in document-id order."""
        out, terms = set(), set()
        stack = [pid]
        while stack:
            x = stack.pop()
            out |= self.out.get(x, set())
            terms |= self.terms.get(x, set())
            stack += provs[x].children if x in provs else []
        out = {t for t in out if not t.startswith(pid + "/")}
        if not ordered:
            return out
        terms &= out
        return sorted(terms) + sorted(out - terms)


def expand(hits, chunks, by_id, graph, provs, from_top: int = 5,
           per_hit: int = 2, top: int = 50):
    """Place up to per_hit provisions that each of the top hits depends
    on directly after it, defined terms first, so that a question about
    'the applicable limitation amount' gets 164(b)(7) next to 164(b)(6).
    A dependency already further down the list is moved up; one already
    above stays where it is."""
    out, seen = [], set()
    rest = list(hits)
    pos = 0
    while rest and len(out) < top:
        i, sc = rest.pop(0)
        if i in seen:
            continue
        out.append((i, sc))
        seen.add(i)
        pos += 1
        if pos > from_top:
            continue
        added = 0
        for target in graph.neighbours(chunks[i].id, provs, ordered=True):
            j = _chunk_for(target, by_id)
            if j is None or j in seen or added >= per_hit:
                continue
            out.append((j, sc))
            seen.add(j)
            added += 1
    return out[:top]


def companions(i, chunks, by_id, graph, provs, per_hit: int = 2):
    """The chunks a hit depends on, defined terms first, delivered with
    the hit as context. Unlike expand(), they do not compete for rank."""
    out = []
    for target in graph.neighbours(chunks[i].id, provs, ordered=True):
        j = _chunk_for(target, by_id)
        if j is not None and j != i and j not in out:
            out.append(j)
        if len(out) >= per_hit:
            break
    return out


def _chunk_for(pid, by_id):
    """The chunk that holds pid: itself, or its nearest ancestor."""
    while pid:
        if pid in by_id:
            return by_id[pid]
        pid = pid.rsplit("/", 1)[0] if pid.count("/") > 2 else None
    return None
