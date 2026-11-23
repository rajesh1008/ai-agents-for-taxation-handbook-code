"""Retrieval finds the provision; the version store decides which text of
it governs. The OLRC release point holds only the current text, so a
question about 2024 retrieved from it gets 2025 law, confidently.

    python -m chapters.ch16_retrieval.as_of
"""
import re
from datetime import date

from chapters.ch14_authority_corpus.build_corpus import build
from levy.retrieval.bm25 import BM25
from levy.retrieval.chunk import structural
from levy.retrieval.filters import governing
from levy.retrieval.hybrid import CitationGraph
from levy.retrieval.uslm import parse

USC = "/workspace/data/usc/usc26.xml"
Q = "limitation on individual deductions for state and local taxes"


def _amounts(text):
    return sorted(set(re.findall(r"\$[0-9]+(?:,[0-9]{3})*", text)))


def run(verbose=True):
    provs = parse(USC)
    chunks = structural(provs, sections={"us/irc/164"})
    bm = BM25([c.text for c in chunks])
    corpus = build()
    graph = CitationGraph(provs)
    known = date(2026, 11, 15)
    out = []
    top = chunks[bm.search(Q, 1)[0][0]]
    for y in (2024, 2025, 2026):
        gov, text = _governing(corpus, top.id, y, known)
        cited = sorted(n for n in graph.neighbours(top.id, provs)
                       if not n.startswith(top.id + "/"))
        cited_amounts = {n: _amounts(_governing(corpus, n, y, known)[1]) for n in cited
                         if n.startswith("us/irc/164/")}
        out.append({"year": y, "retrieved": top.id,
                    "current_text_amounts": _amounts(top.text),
                    "governing": gov,
                    "governing_amounts": _amounts(text),
                    "cited_provisions_amounts": cited_amounts})
    if verbose:
        for r in out:
            print(r)
    return out


def _governing(corpus, pid, y, known):
    parts, by = governing(corpus.store, pid, y, known)
    return "; ".join(sorted(by)) or "no stored version", " ".join(parts)


if __name__ == "__main__":
    run()
