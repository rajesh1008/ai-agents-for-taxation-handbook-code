"""Chapter 17: the tax ontology, graph, multi-hop queries and XBRL."""
from decimal import Decimal

import pytest

from levy.graph.build import add_terms, from_clients, from_forms
from levy.graph.graph import TaxGraph
from levy.graph.ontology import OntologyError
from levy.graph.query import authority_for, downstream, hits, link, upstream
from levy.graph.xbrl import check_paid_by_jurisdiction, company_facts, \
    effective_rate, ixbrl_facts


@pytest.fixture
def tg():
    g = TaxGraph()
    from_forms(g)
    from_clients(g)
    # a sliver of statute, with Chapter 16's kinds of edge
    for pid in ("us/irc/179/b/3/A", "us/irc/179/b/2", "us/irc/179/d/1"):
        if pid not in g.g:
            g.add_node(pid, "Provision")
    g.add_edge("us/irc/179/b/3/A", "CITES", "us/irc/179/b/2", source="t")
    g.add_edge("us/irc/179/a", "CITES", "us/irc/179/d/1", source="t")
    return g


def test_ontology_refuses_bad_edges(tg):
    with pytest.raises(OntologyError):
        tg.add_edge("SchE:28", "FLOWS_TO", "us/irc/179/a", source="x")
    with pytest.raises(OntologyError):
        tg.add_node("x", "Thing")


def test_every_edge_needs_a_source(tg):
    with pytest.raises(ValueError):
        tg.add_edge("SchE:28", "FLOWS_TO", "SchE:32", source="")


def test_edges_are_idempotent(tg):
    n = tg.g.number_of_edges()
    tg.add_edge("SchE:28", "FLOWS_TO", "SchE:32", source="again")
    assert tg.g.number_of_edges() == n


def test_k1_box_1_reaches_agi(tg):
    lines = downstream(tg, "K-1(1120-S):1")
    assert lines[-1] == "1040:11a"
    for x in ("SchE:28", "SchE:41", "Sch1:5", "Sch1:10", "1040:8", "1040:9"):
        assert x in lines


def test_section_179_on_k_line_11_flows_through_4562(tg):
    lines = downstream(tg, "1120-S:K11")
    assert lines.index("4562:12") < lines.index("SchE:28")


def test_upstream_of_line_8(tg):
    up = upstream(tg, "1040:8")
    assert "K-1(1120-S):1" in up and "SchC:31" in up and "1120-S:K1" in up


def test_authority_for_179_with_paths(tg):
    found = {f.provision: f for f in authority_for(tg, "1120-S:K11")}
    for p in ("us/irc/179/b/1", "us/irc/179/b/3/A", "us/irc/179/d/8",
              "us/irc/1366/d/1"):
        assert p in found
    assert found["us/irc/179/d/8"].via == "form"
    assert found["us/irc/179/b/2"].via == "statute"      # one step on
    assert "4562:12" in found["us/irc/179/d/8"].why()


def test_link_finds_named_lines(tg):
    assert link("on Schedule K line 11 of its 1120-S", tg) == ["1120-S:K11"]
    assert link("K-1 box 16 code D", tg) == ["K-1(1120-S):16D"]
    assert link("box 1 of Maya's Schedule K-1 (Form 1120-S)", tg) == []
    assert link("Schedule K-1 box 1 income", tg) == ["K-1(1120-S):1"]
    assert link("Emily's W-2 box 10", tg) == ["W-2:10"]
    assert link("Is the SALT limit lower for a separate return?", tg) == []


def test_hits_rule():
    assert hits("us/irc/1211", "us/irc/1211/b")          # ancestor holds it
    assert hits("us/irc/1211/b/1", "us/irc/1211/b")      # part of it
    assert not hits("us/irc/1212/b", "us/irc/1211/b")


def test_terms_are_curated_with_a_name(tg):
    add_terms(tg, {"daycare": ["us/irc/21/a"]}, curator="R. Kulkarni")
    st = list(tg.out("term:daycare"))
    assert st[0].rel == "MEANS" and "R. Kulkarni" in st[0].source


def test_term_nodes_are_not_authority_relations(tg):
    from levy.graph.ontology import AUTHORITY_RELATIONS
    assert "MEANS" not in AUTHORITY_RELATIONS
    assert "EXPLAINS" not in AUTHORITY_RELATIONS


IX = """<html><body><ix:header><ix:resources>
<xbrli:context id="c-1"><xbrli:entity></xbrli:entity><xbrli:period>
<xbrli:startDate>2025-01-01</xbrli:startDate><xbrli:endDate>2025-12-31</xbrli:endDate>
</xbrli:period></xbrli:context>
<xbrli:context id="c-9"><xbrli:entity><xbrli:segment>
<xbrldi:explicitMember dimension="us-gaap:IncomeTaxAuthorityAxis">country:IN</xbrldi:explicitMember>
</xbrli:segment></xbrli:entity><xbrli:period><xbrli:startDate>2025-01-01</xbrli:startDate>
<xbrli:endDate>2025-12-31</xbrli:endDate></xbrli:period></xbrli:context>
<xbrli:context id="c-8"><xbrli:entity><xbrli:segment>
<xbrldi:explicitMember dimension="us-gaap:IncomeTaxAuthorityAxis">country:MX</xbrldi:explicitMember>
</xbrli:segment></xbrli:entity><xbrli:period><xbrli:startDate>2025-01-01</xbrli:startDate>
<xbrli:endDate>2025-12-31</xbrli:endDate></xbrli:period></xbrli:context>
</ix:resources></ix:header>
<td><ix:nonFraction name="us-gaap:IncomeTaxesPaidNet" contextRef="c-1" unitRef="usd" scale="6" decimals="-5">20.0</ix:nonFraction></td>
<td><ix:nonFraction name="us-gaap:IncomeTaxPaidFederalAfterRefundReceived" contextRef="c-1" unitRef="usd" scale="6" sign="-">0.5</ix:nonFraction></td>
<td><ix:nonFraction name="us-gaap:IncomeTaxPaidStateAndLocalAfterRefundReceived" contextRef="c-1" unitRef="usd" scale="6">1.5</ix:nonFraction></td>
<td><ix:nonFraction name="us-gaap:IncomeTaxPaidForeignAfterRefundReceived" contextRef="c-9" unitRef="usd" scale="6">7.0</ix:nonFraction></td>
<td><ix:nonFraction name="us-gaap:IncomeTaxPaidForeignAfterRefundReceived" contextRef="c-8" unitRef="usd" scale="6">12.0</ix:nonFraction></td>
</body></html>"""


def test_ixbrl_scale_sign_and_dimensions():
    f = ixbrl_facts(IX)
    fed = next(x for x in f if x.concept.endswith("FederalAfterRefundReceived"))
    assert fed.value == Decimal("-500000.0")
    india = next(x for x in f if ("us-gaap:IncomeTaxAuthorityAxis", "country:IN") in x.dims)
    assert india.value == Decimal("7000000.0")


def test_paid_by_jurisdiction_ties_only_with_dimensions():
    f = ixbrl_facts(IX)
    r = check_paid_by_jurisdiction(f, end="2025-12-31")
    assert r["ties"] and r["parts"]["IncomeTaxPaidForeignAfterRefundReceived"] == Decimal("19000000.0")
    plain = [x for x in f if not x.dims]            # what the facts API sees
    assert not check_paid_by_jurisdiction(plain)["ties"]


def test_company_facts_picks_annual_fact():
    d = {"facts": {"us-gaap": {"IncomeTaxExpenseBenefit": {"units": {"USD": [
        {"start": "2025-01-01", "end": "2025-12-31", "val": 150000000, "fy": 2025,
         "fp": "FY", "form": "10-K", "accn": "a1"},
        {"start": "2024-01-01", "end": "2024-12-31", "val": 1, "fy": 2025,
         "fp": "FY", "form": "10-K", "accn": "a1"},
        {"start": "2025-07-01", "end": "2025-09-30", "val": 2, "fy": 2025,
         "fp": "Q3", "form": "10-Q", "accn": "q3"}]}}}}}
    f = company_facts(d, ["us-gaap:IncomeTaxExpenseBenefit"], 2025)
    assert f["us-gaap:IncomeTaxExpenseBenefit"].value == Decimal("150000000")
    assert effective_rate(Decimal(150), Decimal("625.1")) == Decimal("0.2400")


IX2 = IX.replace('</ix:resources>', """<xbrli:context id="c-20"><xbrli:entity><xbrli:segment>
<xbrldi:explicitMember dimension="us-gaap:IncomeTaxAuthorityAxis">us-gaap:ForeignCountryMember</xbrldi:explicitMember>
</xbrli:segment></xbrli:entity><xbrli:period><xbrli:startDate>2025-01-01</xbrli:startDate>
<xbrli:endDate>2025-12-31</xbrli:endDate></xbrli:period></xbrli:context>
<xbrli:context id="c-21"><xbrli:entity><xbrli:segment>
<xbrldi:explicitMember dimension="us-gaap:IncomeTaxAuthorityAxis">us-gaap:ForeignCountryMember</xbrldi:explicitMember>
<xbrldi:explicitMember dimension="srt:StatementGeographicalAxis">country:IN</xbrldi:explicitMember>
</xbrli:segment></xbrli:entity><xbrli:period><xbrli:startDate>2025-01-01</xbrli:startDate>
<xbrli:endDate>2025-12-31</xbrli:endDate></xbrli:period></xbrli:context>
</ix:resources>""").replace('contextRef="c-9"', 'contextRef="c-21"').replace(
    'contextRef="c-8" unitRef="usd" scale="6">12.0', 'contextRef="c-20" unitRef="usd" scale="6">19.0')


def test_total_member_is_not_double_counted():
    f = ixbrl_facts(IX2)
    r = check_paid_by_jurisdiction(f, end="2025-12-31")
    assert r["parts"]["IncomeTaxPaidForeignAfterRefundReceived"] == Decimal("19000000.0")
    assert r["ties"]


def test_graph_checks(tg):
    from levy.graph.checks import flow_cycles, lines_without_authority, \
        terminal_lines
    assert flow_cycles(tg) == []
    t = terminal_lines(tg)
    assert "1040:11a" in t and "1040:12e" in t and "Sch2:4" in t
    tg.add_node("X:1", "Line")
    assert "X:1" in lines_without_authority(tg)
    tg.add_edge("1040:11a", "FLOWS_TO", "SchE:28", source="typo")
    assert flow_cycles(tg)


# --- proposals: software proposes, a person accepts ---------------------
def test_propose_flows_from_instruction_text():
    from levy.graph.proposals import propose_flows
    text = ("Box 4. Interest Income\n"
            "Report interest income on Form 1040 or 1040-SR, line 2b.")
    ps = propose_flows("K-1(1120-S):4", text, "i1120ssk (2025)")
    assert [p.dst for p in ps] == ["1040:2b"]
    assert "line 2b" in ps[0].evidence
    ps = propose_flows("K-1(1120-S):12x", "Report this amount on "
                       "Schedule 1 (Form 1040), line 8z, and on Schedule "
                       "E (Form 1040), line 28.", "doc")
    assert [p.dst for p in ps] == ["Sch1:8z", "SchE:28"]


def test_accept_requires_reviewer_and_records_it():
    from datetime import date
    from levy.graph.proposals import (Proposal, ReviewLog, accept,
                                      reject)
    tg = TaxGraph()
    tg.add_node("K-1(1120-S):2025", "Form")
    tg.add_node("1040:2025", "Form")
    log = ReviewLog()
    p = Proposal("K-1(1120-S):4", "FLOWS_TO", "1040:2b",
                 "Report interest income on Form 1040, line 2b.", "doc")
    with pytest.raises(ValueError):
        accept(tg, p, "", log)
    accept(tg, p, "R. Kulkarni", log, on=date(2026, 12, 18))
    step = [s for s in tg.out("K-1(1120-S):4") if s.dst == "1040:2b"][0]
    assert "accepted by R. Kulkarni, 2026-12-18" in step.source
    assert "1040:2b" in [s.dst for s in tg.out("1040:2025")]
    bad = Proposal("K-1(1120-S):4", "FLOWS_TO", "1040:1a", "x", "doc")
    reject(bad, "J. Navarro", "box 4 is interest, not wages", log)
    assert len(log.accepted) == 1 and len(log.rejected) == 1
    assert "1040:1a" not in [s.dst for s in tg.out("K-1(1120-S):4")]

