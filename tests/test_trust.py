import json
from pathlib import Path

from levy.trust.letter import Client, clauses, consents, variant
from levy.trust.pack import Item, manifest, verify
from levy.trust.vendor import Vendor, decision, review


def test_1040_consents_are_separate_and_per_signer():
    c = Client("a", "1040", joint=True, pune=True, model_provider=True)
    assert len(consents(c)) == 4
    keys = [k.key for k in clauses(c)]
    assert "consent_pune" not in keys and "signatures" in keys


def test_business_consent_in_letter():
    c = Client("b", "1120S", pune=True, model_provider=False)
    assert consents(c) == []
    assert "consent_pune" in [k.key for k in clauses(c)]


def test_residence_notices_and_colorado():
    eu = Client("c", "1040", residence="FR", pune=False)
    co = Client("d", "1040", residence="US-CO",
                systems=frozenset({"S01"}))
    co2 = Client("e", "1040", residence="US-CO",
                 systems=frozenset({"S09"}))
    assert "gdpr_notice" in variant(eu)
    assert "co_admt" not in variant(co)
    assert "co_admt" in variant(co2)


def test_vendor_review_decisions():
    v = Vendor("x", "x", {"customer"}, {"safeguards": True,
                                        "assessment": True,
                                        "breach_hours": 48})
    f = review(v)
    assert decision(f) == "conditional" and f[0].kind == "weak"
    v.terms["assessment"] = False
    assert decision(review(v)) == "hold"
    eea = Vendor("y", "y", {"gdpr"}, {}, outside_eea=False)
    assert "transfer_tool" not in [x.term for x in review(eea)]


def _items(tmp, times):
    from levy.trust.pack import REQUIRED
    out = []
    for k, t in zip(REQUIRED, times):
        p = tmp / f"{k}.json"
        p.write_text(json.dumps({"k": k}))
        out.append(Item(k, p, t))
    return out


T = ["2028-01-29T10:00:00-05:00", "2028-01-29T10:01:00-05:00",
     "2028-01-29T10:02:00-05:00", "2028-02-20T10:00:00-05:00",
     "2028-03-14T11:00:00-04:00", "2028-03-14T11:01:00-04:00",
     "2028-03-14T11:02:00-04:00", "2028-03-16T11:00:00-04:00",
     "2028-03-18T09:00:00-04:00", "2028-03-18T21:00:00-04:00"]


def test_pack_clean_and_tamper(tmp_path):
    it = _items(tmp_path, T)
    m = manifest(it)
    assert verify(it, m) == []
    it[4].path.write_text("{}")
    assert any("hash mismatch" in p for p in verify(it, m))


def test_pack_chain_and_order(tmp_path):
    it = _items(tmp_path, T)
    m = manifest(it)
    m[2]["sha256"] = "0" * 64
    assert any("chain broken" in p for p in verify(it, m))
    t2 = list(T)
    t2[8] = "2028-03-15T09:00:00-04:00"
    it2 = _items(tmp_path, t2)
    assert "order: form_8879 before review_signoff" in verify(
        it2, manifest(it2))


def test_order_across_offsets(tmp_path):
    # the night clocks fall back: 01:10 EST (06:10Z) is later than
    # 01:30 EDT (05:30Z), though its string sorts first
    t2 = list(T)
    t2[3] = "2028-11-05T01:30:00-04:00"
    t2[4] = "2028-11-05T01:10:00-05:00"
    t2[5:] = ["2028-11-05T02:00:00-05:00"] * 5
    it = _items(tmp_path, t2)
    assert not any("computation before" in p
                   for p in verify(it, manifest(it)))
