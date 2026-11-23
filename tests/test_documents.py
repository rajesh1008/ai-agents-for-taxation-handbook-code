"""Chapter 15: levy.documents."""
from datetime import date
from decimal import Decimal

import pytest

from levy.core.money import D
from levy.documents import synth
from levy.documents.checks import (w2_internal, w2_vs_paystub, corroborated,
                                   implicated, rsu_basis_gap)
from levy.documents.einvoice import (compare, gstin_ok, new_test_key, read_qr,
                                     sign_qr)
from levy.documents.extract import (Extraction, FieldValue, from_text_layer,
                                    parse_vlm, score)
from levy.documents.readiness import Expected, Status, check
from levy.documents.routing import Router, State
from levy.documents.schema import UnknownSchema, check_box12, coerce, schema
from chapters.ch15_documents.fixtures import (all_stubs, all_w2s, carter_w2s,
                                              carter_stubs)

S25 = schema("W-2", 2025)


def ex_from_truth(w, **override):
    ex = Extraction("t", "W-2", w.year)
    for n, v in w.truth().items():
        if n != "box12":
            ex.fields[n] = FieldValue(n, v, str(v), 0.95, "vlm")
    ex.box12 = list(w.box12)
    for n, v in override.items():
        ex.fields[n] = FieldValue(n, v, str(v), 0.95, "vlm")
    return ex


def test_schema_versions_differ_on_box12():
    assert check_box12(S25, [("TT", D(100))])
    assert not check_box12(schema("W-2", 2026), [("TT", D(100))])
    with pytest.raises(UnknownSchema):
        schema("W-2", 2019)


@pytest.mark.parametrize("raw,ok", [("1,284.00", True), ("26,811,40", False),
                                    ("1.284,00", False), ("12O4", False),
                                    ("$7,874.00", True), ("118600", True)])
def test_money_coercion_refuses_guesses(raw, ok):
    spec = S25.spec("wages")
    if ok:
        assert isinstance(coerce(spec, raw), Decimal)
    else:
        with pytest.raises(ValueError):
            coerce(spec, raw)


def test_synthetic_w2s_are_self_consistent():
    for key, w in all_w2s().items():
        bad = [f for f in w2_internal(ex_from_truth(w)) if not f.ok]
        assert not bad, (key, bad)
        assert all(f.ok for f in w2_vs_paystub(ex_from_truth(w), all_stubs()[key]))


def test_james_w2_numbers_match_chapter9():
    j = carter_w2s()["james"]
    assert (j.wages, j.ss_wages, j.ss_tax, j.medicare_tax) == (
        D("182910"), D("176100"), D("10918.20"), D("3050.64"))


def test_text_layer_reads_everything():
    for key, w in all_w2s().items():
        ex = from_text_layer(key, synth.text_layer(synth.w2_pdf(w)), S25)
        sc = score(ex, w.truth(), [n for n in w.truth() if n != "box12"])
        assert all(sc.values()), (key, sc)
        assert ex.box12 == [(c, D(a)) for c, a in w.box12]


def test_checks_catch_a_misread_digit():
    w = carter_w2s()["emily"]
    ex = ex_from_truth(w, ss_wages=D("121000.00"))       # 7 read as 1
    bad = implicated(w2_internal(ex))
    assert "ss_wages" in bad and "ss_tax" in bad


def test_box2_has_no_internal_check_only_the_stub_corroborates_it():
    w = carter_w2s()["james"]
    ex = ex_from_truth(w)
    assert "fed_withholding" not in corroborated(w2_internal(ex))
    assert "fed_withholding" in corroborated(
        w2_vs_paystub(ex, carter_stubs()["james"]))


def test_router_needs_corroboration_and_flags_unparseable():
    w = carter_w2s()["james"]
    ex = ex_from_truth(w)
    ex.fields["fed_withholding"] = FieldValue("fed_withholding", None,
                                              "26,811,40", 0.0, "ocr", "bad")
    r = Router(threshold=0.70)
    only_internal = r.route(ex, S25, w2_internal(ex))
    assert only_internal["wages"].state == State.NEEDS_REVIEW
    assert only_internal["fed_withholding"].state == State.NEEDS_REVIEW
    full = r.route(ex, S25, w2_internal(ex) + w2_vs_paystub(ex, carter_stubs()["james"]))
    assert full["wages"].state == State.AUTO_ACCEPTED
    ex.fields.pop("fed_withholding")
    assert r.route(ex, S25, [])["fed_withholding"].state == State.ASK_CLIENT


def test_name_swap_is_caught_by_the_payroll_record():
    w = all_w2s()["hannah"]
    ex = ex_from_truth(w, employer_name="Hannah J Brooks")
    stub = all_stubs()["hannah"]
    assert "employer_name" in implicated(w2_vs_paystub(ex, stub))


def test_parse_vlm_json_and_nulls():
    txt = ('Here: {"fields": {"wages": {"value": "118,600.00", "confidence": 0.97},'
           ' "fed_withholding": {"value": null, "confidence": 0.2, "note": "glare"}},'
           ' "box12": [["D", "8,400.00"]]}')
    ex = parse_vlm("x", txt, S25)
    assert ex.value("wages") == D("118600.00")
    assert ex.value("fed_withholding") is None
    assert ex.box12 == [("D", D("8400.00"))]


def test_rsu_zero_basis_is_a_finding():
    f = rsu_basis_gap([("RSU TSL-22 154 sh", D(0)), ("BTC 0.05", None)],
                      {"TSL-22": D("87.50")})
    assert len(f) == 1 and not f[0].ok


def test_gstin_check_character():
    assert gstin_ok("27AAPFU0939F1ZV")
    assert not gstin_ok("27AAPFU0939F1ZW")
    assert not gstin_ok("27AAPFU0939F1Z")


def test_signed_qr_verifies_and_detects_mismatch_and_forgery():
    k = new_test_key()
    payload = {"SellerGstin": "27AABCT7342M1ZY", "BuyerGstin": "27AAFCN4821K1ZA",
               "DocNo": "A1", "DocDt": "27/11/2026", "TotInvVal": 427000,
               "ItemCnt": 3, "MainHsnCode": "73259999", "Irn": "ab" * 32}
    qr = read_qr(sign_qr(payload, k), k.public_key())
    assert qr.verified
    assert compare(qr, {"total_value": "472000"}) == [
        ("total_value", "QR 427000 vs printed 472000")]
    assert not read_qr(sign_qr(payload, new_test_key()), k.public_key()).verified
    assert not read_qr("garbage", k.public_key()).verified


def test_readiness_flags_missing_and_surprise():
    exp = [Expected("W-2:A", "W-2", "A", "line 1a", "2027-02-01"),
           Expected("1099-B:F", "1099-B", "F", "8949", "2027-02-16")]
    r = check("C", exp, {"W-2:A": "d1", "W-2:New": "d2"}, {"W-2:A"})
    assert r.items["1099-B:F"] == Status.MISSING
    assert r.items["W-2:New"] == Status.SURPRISE
    assert not r.ready
    r2 = check("C", exp, {"W-2:A": 1, "1099-B:F": 2}, {"W-2:A", "1099-B:F"})
    assert r2.ready


def test_readiness_due_dates_roll_past_holidays():
    from chapters.ch15_documents.carters_readiness import W2_DUE, B_DUE
    assert W2_DUE == date(2027, 2, 1) and B_DUE == date(2027, 2, 16)


def test_consolidated_lots_must_add_to_summary():
    from levy.documents.checks import consolidated_totals
    lots = [("A", D("5775.00"), D("0")), ("A", D("15246.00"), D("0")),
            ("A", D("5748.00"), D("0")), ("A", D("13860.00"), D("0"))]
    ok = consolidated_totals(lots, {"A": (D("40629.00"), D("0"))})
    assert all(f.ok for f in ok)
    bad = consolidated_totals(lots[:3], {"A": (D("40629.00"), D("0"))})
    assert not bad[0].ok
