"""Building the graph: statutes, forms, clients."""
from __future__ import annotations

from .graph import TaxGraph
from . import forms_us2025 as F

STATUTE_SOURCE = "OLRC USLM Title 26, release point 119-142"


def from_statute(tg: TaxGraph, provs, citation_graph, sections=None):
    """Provision nodes with CITES and USES_TERM edges from Chapter 16's
    citation graph. Returns the number of dangling targets skipped."""
    keep = (lambda pid: True) if sections is None else (
        lambda pid: pid.split("/")[2] in sections)
    for pid, p in provs.items():
        if keep(pid):
            tg.add_node(pid, "Provision", heading=p.heading, level=p.level)
    tg.add_node("us", "Jurisdiction")
    dangling = 0
    for src, targets in citation_graph.out.items():
        if src not in tg.g:
            continue
        terms = citation_graph.terms.get(src, set())
        for t in targets:
            if t not in tg.g:
                dangling += 1
                continue
            rel = "USES_TERM" if t in terms else "CITES"
            src_note = (STATUTE_SOURCE + ": defined-term heading match"
                        if rel == "USES_TERM" else STATUTE_SOURCE)
            tg.add_edge(src, rel, t, source=src_note)
    return dangling


def _ensure_provision(tg, pid):
    if pid not in tg.g:
        tg.add_node(pid, "Provision")


def from_forms(tg: TaxGraph):
    """Form, Line, FLOWS_TO, GOVERNED_BY and LIMITED_BY from the 2025 data."""
    for fid, title in F.FORMS.items():
        tg.add_node(fid, "Form", title=title)

    def line(lid):
        form = lid.split(":")[0] + ":2025"
        if lid not in tg.g:
            tg.add_node(lid, "Line", form=form)
            tg.add_edge(form, "HAS_LINE", lid, source=F.FORMS[form])
        return lid
    for a, b, src in F.FLOWS:
        tg.add_edge(line(a), "FLOWS_TO", line(b), source=src)
    for table, rel in ((F.GOVERNED_BY, "GOVERNED_BY"),
                       (F.LIMITED_BY, "LIMITED_BY")):
        for lid, pids in table.items():
            for pid in pids:
                _ensure_provision(tg, pid)
                tg.add_edge(line(lid), rel, pid,
                            source="Ashgrove line-to-authority map, "
                                   "reviewed J. Navarro")


def from_clients(tg: TaxGraph):
    """The parts of Ashgrove's engagement records the examples need."""
    rec = "Ashgrove engagement record"
    tg.add_node("person:maya-torres", "Person", name="Maya Torres")
    tg.add_node("entity:lakeview", "Entity", name="Lakeview Bakery Inc",
                election="S corporation")
    tg.add_node("us-in", "Jurisdiction")
    tg.add_edge("person:maya-torres", "OWNS", "entity:lakeview",
                source=rec, pct=100)
    tg.add_edge("entity:lakeview", "FILES", "1120-S:2025", source=rec)
    tg.add_edge("entity:lakeview", "ISSUES", "K-1(1120-S):2025", source=rec)
    tg.add_edge("person:maya-torres", "FILES", "1040:2025", source=rec)
    tg.add_edge("entity:lakeview", "IN", "us-in", source=rec)
    tg.add_node("person:tomas-reyes", "Person", name="Tomás Reyes")
    tg.add_node("entity:casa-reyes", "Entity", name="Casa Reyes Taqueria LLC",
                election="disregarded")
    tg.add_edge("person:tomas-reyes", "OWNS", "entity:casa-reyes",
                source=rec, pct=100)
    tg.add_edge("person:tomas-reyes", "FILES", "1040:2025", source=rec)


def add_terms(tg: TaxGraph, terms, curator: str):
    """Client vocabulary: Term MEANS Provision, written by a person."""
    for word, targets in terms.items():
        tid = "term:" + word
        tg.add_node(tid, "Term", word=word)
        for t in targets:
            _ensure_provision(tg, t)
            tg.add_edge(tid, "MEANS", t, source=f"term map, {curator}")
