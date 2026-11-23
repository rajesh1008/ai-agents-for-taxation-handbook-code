"""Chapter 37: schemas, business rules, the gate and the experiments."""
import json
import re

from levy.schema import artefacts as A
from levy.schema import gate as G
from levy.schema import gst_irn
from levy.schema import rules as R
from chapters.ch37_schema_gates import gate_exp, intake_exp, irn_exp
from chapters.ch37_schema_gates import lab37, order_exp
from chapters.ch37_schema_gates.intake import NOTES, score
from chapters.ch37_schema_gates.invoices import INVOICES, build

US = R.us_rules("test", levy_rules=True)


def test_published_schema_audit():
    pub, info = gst_irn.load_published()
    assert info == {"valid_json_as_published": False,
                    "line_breaks_in_strings": 20, "trailing_commas": 1}
    assert len(gst_irn.audit(pub)) == 47


def test_published_schema_checks_only_the_top_level():
    bad = {"Version": 1, "TranDtls": {}, "DocDtls": {},
           "SellerDtls": {}, "BuyerDtls": {}, "ItemList": "none",
           "ValDtls": {}}
    assert gst_irn.errors(bad, "published") == []
    assert len(gst_irn.errors(bad)) == 21


def test_decoding_schema_has_no_lookaround():
    s = json.dumps(gst_irn.decoding_schema())
    assert "(?" not in s and '"description"' not in s


def test_ssn_validity_by_environment():
    assert R.ssn_valid("401-00-2231", "test")
    assert not R.ssn_valid("401-00-2231", "production")
    assert R.ssn_valid("000-00-0000", "test")      # Pub 1436 allows
    assert not R.ssn_valid("000-00-0000", "production")
    assert R.placeholder_ssn("000-00-4471")
    assert R.placeholder_ssn("123-45-0000")
    assert not R.placeholder_ssn("401-00-2231")


def test_null_enum_fix():
    assert None not in A.HOUSEHOLD["properties"]["filing_status"]["enum"]
    assert None in A.HOUSEHOLD_V2["properties"]["filing_status"]["enum"]


def test_gold_records_pass_or_ask_as_designed():
    out = {}
    for n in NOTES:
        rec = dict(n["gold"], missing=[], status_evidence=None)
        if rec["filing_status"] is not None:
            rec.pop("status_evidence")
        schema = A.HOUSEHOLD_V2 if "status_evidence" in rec \
            else A.HOUSEHOLD
        out[n["id"]] = G.decide(json.dumps(rec), schema, US,
                                n["note"]).outcome
    assert out["N07"] == out["N08"] == G.ASK      # client's own faults
    assert out["N05"] == G.ASK                    # nobody qualifying
    assert out["N21"] == G.PASS                   # status null, allowed
    assert out["N01"] == G.PASS


def test_evidence_check():
    note = "David Park, single, SSN 472-00-1450."
    ok = {"filing_status": "single", "status_evidence": "single"}
    bad = {"filing_status": "hoh", "status_evidence": "single"}
    made = {"filing_status": "hoh", "status_evidence": "head of household"}
    assert G.evidence_check(note, ok) == []
    assert G.evidence_check(note, bad)[0].rule == "L-EVIDENCE"
    assert "not a quote" in G.evidence_check(note, made)[0].message


def test_source_check_numbers_and_ids():
    f = G.source_check({"a": [{"b": 4590.0}], "s": "443-00-3310"},
                       "CGST Rs 4,590; SSN 443-00-3310")
    assert f(R.Finding("x", R.ERROR, "a/0/b", ""))
    assert f(R.Finding("x", R.ERROR, "s", ""))
    g = G.source_check({"a": 4608.0}, "CGST Rs 4,590")
    assert not g(R.Finding("x", R.ERROR, "a", ""))


def test_within_treats_absent_as_zero():
    assert R.within(None, 0) and R.within(2344, 2345.04)
    assert not R.within(2343.99, 2345.04)


def test_engine_invoices_and_rules():
    seen = {}
    for inv in INVOICES:
        p = build(inv, inv.get("taxes_as_written"))
        assert gst_irn.errors(p) == []
        seen[inv["id"]] = sorted({f.rule for f in R.run(R.gst_rules(), p)})
    assert seen["E6"] == ["GST-ITEM-SUM"] and seen["E7"] == ["GST-DATE"]
    assert all(v == [] for k, v in seen.items() if k not in ("E6", "E7"))
    assert build(INVOICES[0])["ValDtls"]["TotInvVal"] == 107380.0


def test_exp1_intake_summary():
    s = intake_exp.summary()
    assert (s["prompt"]["valid"], s["strict"]["valid"]) == (22, 24)
    assert s["strict_req"]["invented"] == 8
    assert s["strict"]["notes_with_invention"] == ["N21"]


def test_exp2_exp3_gate_and_repair():
    s = gate_exp.summary()
    assert s["exp2"]["outcomes"] == {"PASS": 15, "ASK": 9}
    assert s["exp2"]["invented"] == []
    assert s["exp3"]["v2/naive"]["model_rounds"] == 17
    assert s["exp3"]["v2/routed"]["model_rounds"] == 0
    d = json.loads((gate_exp.HERE / "gate_results.json").read_text())
    n05 = next(x for x in d["exp3"] if x["id"] == "N05" and
               x["start"] == "v2" and x["policy"] == "naive")
    assert n05["final"] == "PASS"
    assert json.loads(n05["trail"][-1]["text"])["filing_status"] is None


def test_exp4_key_order():
    s = order_exp.summary()
    assert s["tax_first"]["right"] == 0
    assert s["working_first"]["right"] == 32
    assert len(s["tax_first"]["unparsed"]) == 1


def test_exp5_irn_arms():
    s = irn_exp.summary()
    assert [s["facts"][k][0] for k in sorted(s["facts"])] == \
        ["PASS"] * 5 + ["ASK", "ASK"]
    assert all(v[2][0] == 0 for arm in ("prompt", "strict", "facts")
               for v in s[arm].values())          # published: nothing
    assert s["strict"]["E1"][0] == "REPAIR"


def test_lab37():
    d = lab37.run()
    assert all(r["levy"] == r["expected"] for r in d["rows"])
    assert d["leaks"]["levy"] == []
    assert d["leaks"]["fail_open"] == ["F1", "F3", "F4", "F5"]
