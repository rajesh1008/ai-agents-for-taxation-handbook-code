"""Tests for tracing, lineage, the Merkle log and retention
(Chapter 60)."""
from datetime import date

import pytest

from levy.obs import merkle as M
from levy.obs.lineage import Lineage
from levy.obs.retention import Hold, Item, decide, erasure, expires
from levy.obs.trace import (Tracer, critical_path, parse_traceparent,
                            traceparent)


def test_traceparent_roundtrip_and_rejects():
    tp = traceparent("4bf92f3577b34da6a3ce929d0e0e4736", "00f067aa0ba902b7")
    assert parse_traceparent(tp) == ("4bf92f3577b34da6a3ce929d0e0e4736",
                                     "00f067aa0ba902b7", True)
    for bad in ("00-" + "0" * 32 + "-00f067aa0ba902b7-01",
                "00-4BF92F3577B34DA6A3CE929D0E0E4736-00f067aa0ba902b7-01",
                "garbage"):
        with pytest.raises(ValueError):
            parse_traceparent(bad)


def test_spans_refuse_content_and_find_critical_path():
    tr = Tracer()
    tid = tr.new_trace("R1")
    with pytest.raises(ValueError):
        tr.span(tid, None, "chat", 0, 1,
                **{"gen_ai.input.messages": "SSN 123"})
    root = tr.span(tid, None, "return", 0, 100)
    tr.span(tid, root.span_id, "extract", 0, 10)
    last = tr.span(tid, root.span_id, "hold", 10, 100)
    assert critical_path(tr.spans, root.span_id)[-1] is last


def test_lineage_queries():
    g = Lineage()
    for n, k in (("1099-B", "document"), ("proceeds", "fact"),
                 ("line 7", "line"), ("AGI", "line"),
                 ("IRC 1001", "authority"), ("line 99", "line")):
        g.node(n, k)
    g.edge("1099-B", "proceeds")
    g.edge("proceeds", "line 7")
    g.edge("line 7", "AGI")
    g.edge("line 7", "IRC 1001")
    assert g.downstream("1099-B") >= {"line 7", "AGI"}
    assert "1099-B" in g.upstream("AGI")
    assert g.orphans() == {"line 99"}
    assert g.unsupported() == {"AGI", "line 99"}


def test_merkle_proofs():
    L = [M.leaf(str(i).encode()) for i in range(13)]
    root = M.mth(L)
    for m in range(13):
        assert M.verify_inclusion(m, 13, L[m], M.inclusion_proof(m, L),
                                  root)
    p = M.consistency_proof(7, L)
    assert M.verify_consistency(7, 13, M.mth(L[:7]), root, p)
    L2 = list(L)
    L2[3] = M.leaf(b"edited")
    assert not M.verify_consistency(7, 13, M.mth(L2[:7]), root, p)


def test_retention_hold_and_erasure():
    filed = date(2028, 4, 10)
    text = Item("prompt_text", "C1", 2027, filed, filed)
    row = Item("ledger_row", "C1", 2027, filed, filed)
    later = date(2031, 6, 1)
    assert decide(text, later, []) == "redact_text"
    assert decide(row, later, []) == "keep"
    h = Hold("C1", (2027,), "exam", date(2029, 10, 10))
    assert decide(text, later, [h]) == "hold"
    assert erasure(text, later, [h]) == "restrict"
    assert erasure(text, later, []) == "erase"
    f8879 = Item("form_8879", "C1", 2027, date(2028, 3, 1),
                 date(2028, 3, 1), due=date(2028, 4, 17))
    assert expires(f8879) == date(2031, 4, 17)


def test_basis_records_follow_the_asset():
    rec = Item("basis_record", "C1", 2019, None, date(2019, 6, 1))
    assert decide(rec, date(2040, 1, 1), []) == "keep"
    sold = Item("basis_record", "C1", 2019, None, date(2019, 6, 1),
                disposal_filed=date(2034, 4, 10))
    assert expires(sold) == date(2041, 4, 10)
