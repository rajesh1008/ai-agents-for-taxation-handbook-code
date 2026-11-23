"""Chapter 16: retrieval over the code. Uses a tiny USLM file so the
tests run without the 100 MB Title 26 download or any model."""
import textwrap

import pytest

from levy.retrieval.bm25 import BM25, tokens
from levy.retrieval.chunk import Chunk, structural, windows
from levy.retrieval.evaluate import evaluate, hits_gold
from levy.retrieval.hybrid import CitationGraph, _chunk_for, expand, rrf
from levy.retrieval.uslm import full_text, parse, path_heading, to_id
from levy.retrieval.weigh import citable

XML = textwrap.dedent("""\
<?xml version="1.0" encoding="UTF-8"?>
<uscDoc xmlns="http://xml.house.gov/schemas/uslm/1.0">
<main><title identifier="/us/usc/t26">
<section identifier="/us/usc/t26/s164"><num value="164">Sec. 164.</num>
<heading>Taxes</heading>
<subsection identifier="/us/usc/t26/s164/b"><num value="b">(b)</num>
<heading>Definitions and special rules</heading>
<paragraph identifier="/us/usc/t26/s164/b/6"><num value="6">(6)</num>
<heading>Limitation on individual deductions</heading>
<content>The aggregate amount of taxes taken into account shall not exceed
the applicable limitation amount determined under
<ref href="/us/usc/t26/s164/b/7">paragraph (7)</ref>.<ref class="footnoteRef">1</ref></content>
<note type="footnote">1 So in original.</note>
</paragraph>
<paragraph identifier="/us/usc/t26/s164/b/7"><num value="7">(7)</num>
<heading>Applicable limitation amount</heading>
<content>The applicable limitation amount is $40,000 for 2025.</content>
</paragraph>
</subsection>
</section>
<section identifier="/us/usc/t26/s7503"><num value="7503">Sec. 7503.</num>
<heading>Time for performance of acts where last day falls on Saturday,
Sunday, or legal holiday</heading>
<content>When the last day prescribed for performing any act falls on
Saturday, Sunday, or a legal holiday, the act shall be considered
timely if performed on the next succeeding day.</content>
</section>
</title></main></uscDoc>
""")


@pytest.fixture()
def provs(tmp_path):
    p = tmp_path / "t26.xml"
    p.write_text(XML)
    return parse(str(p))


def test_ids_and_tree(provs):
    assert to_id("/us/usc/t26/s164/b/6") == "us/irc/164/b/6"
    assert to_id("/us/usc/t42/s1") is None
    assert set(provs) == {"us/irc/164", "us/irc/164/b", "us/irc/164/b/6",
                          "us/irc/164/b/7", "us/irc/7503"}
    assert provs["us/irc/164/b"].children == ["us/irc/164/b/6", "us/irc/164/b/7"]


def test_footnotes_dropped_refs_kept(provs):
    t = provs["us/irc/164/b/6"].own_text
    assert "So in original" not in t and not t.endswith("1")
    assert provs["us/irc/164/b/6"].refs == ["us/irc/164/b/7"]


def test_path_heading_and_full_text(provs):
    h = path_heading(provs, "us/irc/164/b/7")
    assert h.startswith("Sec. 164 Taxes > (b)") and h.endswith("amount")
    assert "(7) Applicable limitation amount" in full_text(provs, "us/irc/164")


def test_structural_chunks_carry_their_path(provs):
    ch = structural(provs, max_words=30)
    by = {c.id: c for c in ch}
    assert "us/irc/164/b/7" in by
    assert by["us/irc/164/b/7"].text.startswith("Sec. 164 Taxes")
    assert "$40,000" in by["us/irc/164/b/7"].text
    whole = structural(provs, max_words=300)
    assert {c.id for c in whole} == {"us/irc/164", "us/irc/7503"}


def test_windows_cover_spans(provs):
    w = windows(provs, size=12, overlap=4)
    assert all(c.id.split("#")[0] in ("us/irc/164", "us/irc/7503") for c in w)
    assert any("us/irc/164/b/7" in c.covers for c in w)
    assert not any("us/irc/7503" in c.covers and "us/irc/164/b/7" in c.covers
                   for c in w)


def test_legal_tokens():
    t = tokens("Under section 164(b)(6) and Reg. 1.6662-4, $40,400 cap; 199A")
    assert "164(b)(6)" in t and "1.6662-4" in t and "$40,400" in t
    assert "199a" in t


def test_bm25_ranks_exact_citation_first(provs):
    ch = structural(provs, max_words=30)
    bm = BM25([c.text for c in ch])
    top = bm.search("applicable limitation amount $40,000", 3)
    assert ch[top[0][0]].id == "us/irc/164/b/7"


def test_rrf_needs_no_calibration():
    a = [(1, 99.0), (2, 50.0), (3, 1.0)]
    b = [(2, 0.91), (3, 0.90), (1, 0.10)]
    fused = rrf([a, b])
    assert fused[0][0] == 2
    assert rrf([a, [(i, s * 1000) for i, s in b]]) == fused


def test_graph_expansion_pulls_in_definition(provs):
    ch = structural(provs, max_words=30)
    by_id = {c.id: i for i, c in enumerate(ch)}
    g = CitationGraph(provs)
    assert "us/irc/164/b/7" in g.out["us/irc/164/b/6"]
    i6 = by_id["us/irc/164/b/6"]
    i7 = by_id["us/irc/164/b/7"]
    i75 = by_id["us/irc/7503"]
    out = expand([(i6, 1.0), (i75, 0.9)], ch, by_id, g, provs)
    assert [i for i, _ in out] == [i6, i7, i75]        # placed right after
    out = expand([(i6, 1.0), (i75, 0.9), (i7, 0.1)], ch, by_id, g, provs)
    assert [i for i, _ in out] == [i6, i7, i75]        # moved up, not repeated
    out = expand([(i75, 0.9), (i6, 1.0)], ch, by_id, g, provs, from_top=1)
    assert [i for i, _ in out] == [i75, i6]            # only the top is expanded
    assert _chunk_for("us/irc/164/b/7/A/i", by_id) == by_id["us/irc/164/b/7"]


def test_hit_rule_is_not_same_section():
    lead = Chunk("us/irc/164", "lead", ("us/irc/164",), "164")
    part = Chunk("us/irc/164/b/6/A", "x", ("us/irc/164/b/6/A",), "164")
    whole = Chunk("us/irc/164/b", "x", ("us/irc/164/b", "us/irc/164/b/6"), "164")
    assert not hits_gold(lead, ["us/irc/164/b/6"])
    assert hits_gold(part, ["us/irc/164/b/6"])
    assert hits_gold(whole, ["us/irc/164/b/6"])


def test_evaluate_recall_and_mrr():
    ch = [Chunk("a", "", ("us/irc/1",), "1"), Chunk("b", "", ("us/irc/2",), "2")]
    r = evaluate([[(1, 1.0), (0, 0.5)], [(1, 1.0)]], ch,
                 [["us/irc/1"], ["us/irc/9"]], ks=(1, 2))
    assert r["recall"] == {1: 0.0, 2: 0.5}
    assert r["mrr"] == pytest.approx(0.25)
    assert r["first"] == [1, None]


def test_publications_explain_but_are_not_cited():
    ch = [Chunk("p526#1", "", ("p526",), "", kind="publication"),
          Chunk("us/irc/170/p", "", ("us/irc/170/p",), "170")]
    cite, explain = citable([(0, 0.9), (1, 0.8)], ch)
    assert [i for i, _ in cite] == [1] and [i for i, _ in explain] == [0]


def test_defined_term_edge(provs):
    g = CitationGraph(provs, terms=True)
    assert g.term_edges == 0          # (6) already cites (7) by ref tag
    p6 = provs["us/irc/164/b/6"]
    p6.refs = []
    p6.own_text = "shall not exceed the applicable limitation amount."
    g2 = CitationGraph(provs, terms=False)
    assert "us/irc/164/b/7" not in g2.out["us/irc/164/b/6"]
    g3 = CitationGraph(provs, terms=True)
    assert "us/irc/164/b/7" in g3.out["us/irc/164/b/6"]
    assert g3.term_edges >= 1


def test_filters_version_and_jurisdiction():
    from datetime import date
    from chapters.ch14_authority_corpus.build_corpus import build
    from levy.retrieval.filters import governing, jurisdiction
    store = build().store
    known = date(2026, 11, 15)
    t2024, by2024 = governing(store, "us/irc/164/b/6", 2024, known)
    assert by2024 == {"Pub. L. 115-97, s.11042"}
    assert "$10,000" in " ".join(t2024)
    t2026, by2026 = governing(store, "us/irc/164/b/7", 2026, known)
    assert "$40,400" in " ".join(t2026) and by2026 == {"Pub. L. 119-21, s.70120"}
    assert governing(store, "us/irc/164/b/7", 2024, known) == ([], set())
    # known before July 2025: the amendment cannot be used for 2025
    t, by = governing(store, "us/irc/164/b/6", 2025, date(2025, 6, 30))
    assert by == {"Pub. L. 115-97, s.11042"}
    ch = [Chunk("us/irc/1", "", (), "1"), Chunk("in/ita2025/202", "", (), "202")]
    assert jurisdiction([(0, 1.0), (1, 0.9)], ch, "IN") == [(1, 0.9)]


def test_companions_defined_terms_first(provs):
    from levy.retrieval.hybrid import companions
    ch = structural(provs, max_words=30)
    by_id = {c.id: i for i, c in enumerate(ch)}
    p6 = provs["us/irc/164/b/6"]
    p6.refs = []
    p6.own_text = "taxes under section 7503 shall not exceed the applicable limitation amount."
    g = CitationGraph(provs)
    c = companions(by_id["us/irc/164/b/6"], ch, by_id, g, provs, per_hit=1)
    assert [ch[j].id for j in c] == ["us/irc/164/b/7"]
