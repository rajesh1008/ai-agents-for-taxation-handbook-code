from datetime import date

import pytest

from levy.core.money import D
from levy.indirect import bas, gst, salestax as st, vat
from levy.rules.ty2025 import OutOfScope


@pytest.mark.parametrize("state,sales,n,expected", [
    ("IN", D(100000), 500, False),     # transaction test repealed; "exceeds"
    ("IN", D(100001), 0, True),
    ("MI", D(50000), 201, True),
    ("IL", D(100000), 0, True),        # "or more"
    ("NY", D(520000), 85, False),      # both tests required
    ("NY", D(520000), 101, True),
    ("FL", D(95000), 230, False),      # no transaction test
    ("CA", D(500000), 0, False),
])
def test_economic_nexus(state, sales, n, expected):
    assert st.has_nexus(state, sales, n) is expected


def test_nexus_refuses_unknown_state_and_physical_presence_wins():
    with pytest.raises(OutOfScope):
        st.has_nexus("WI", D(300000), 70)
    assert st.has_nexus("WI", D(0), 0, physical_presence=True)


def test_lakeview_basket():
    from chapters.ch11_indirect_tax.lakeview_counter import run
    taxable, tax, total = run(verbose=False)
    assert taxable == D("31.50") and tax == D("2.21") and total == D("59.21")


def test_certificates():
    from chapters.ch11_indirect_tax.northbridge_nexus import certificates, nexus_scan
    nx, refused = nexus_scan(verbose=False)
    assert nx == {"MI", "IN", "OH", "IL", "TX", "CA"} and refused == ["WI", "PA"]
    out = certificates(nx, verbose=False)
    assert not out["Ohio distributor"].taxable and not out["Indiana distributor"].taxable
    assert out["Illinois OEM"].tax == D("3000.00") and out["Illinois OEM"].local_rate_required
    assert "unsigned" in out["Michigan OEM"].reason
    assert "REVIEW" in out["California distributor"].reason


def test_certificate_expiry_and_reason():
    c = st.Certificate("b", "IN", "ST-105", "resale", "IN-1", expires=date(2025, 12, 31))
    assert st.certificate_status(c, "IN", "resale", date(2026, 1, 2)).startswith("INVALID: expired")
    c2 = st.Certificate("b", "IN", "ST-105", "manufacturing", "IN-1")
    assert "certificate is for manufacturing" in st.certificate_status(c2, "IN", "resale",
                                                                         date(2026, 1, 2))


def test_food_rules_refused_outside_sst():
    with pytest.raises(OutOfScope):
        st.determine(st.Line("bagel", D(3), "bakery_item"), "CA", {"CA"}, store_state="CA")


@pytest.mark.parametrize("supply,mech,rate", [
    (vat.Supply("goods", "DE", "DE", True, True), "domestic VAT", "0.19"),
    (vat.Supply("goods", "DE", "FR", True, True), "exempt intra-Community", "0"),
    (vat.Supply("goods", "DE", "PL", True, False), "not met", "0.19"),
    (vat.Supply("services", "DE", "NL", True, True), "reverse charge", "0"),
    (vat.Supply("services", "DE", "AT", False, tbe=True, eu_b2c_cross_border_ytd=D(64000)),
     "OSS", "0.20"),
    (vat.Supply("services", "DE", "AT", False, tbe=True, eu_b2c_cross_border_ytd=D(9000)),
     "supplier's VAT", "0.19"),
    (vat.Supply("goods", "DE", "IT", False, eu_b2c_cross_border_ytd=D(25000)), "OSS", "0.22"),
    (vat.Supply("goods", "DE", "NON-EU", True), "export", "0"),
])
def test_eu_treatment(supply, mech, rate):
    t = vat.eu_treatment(supply)
    assert mech in t.mechanism and t.rate == D(rate)


def test_eu_special_refused():
    with pytest.raises(OutOfScope):
        vat.eu_treatment(vat.Supply("services", "DE", "FR", False, special="event"))


def test_uk_nine_box_and_registration():
    from chapters.ch11_indirect_tax.northbridge_vat import UK_Q3_2026
    b = vat.uk_nine_box(UK_Q3_2026)
    assert b["1"] == D("248000.00") and b["4"] == D("146400.00") and b["5"] == D("101600.00")
    assert b["6"] == 1420000 and b["7"] == 780000 and b["direction"] == "payable"
    assert vat.uk_nine_box([vat.UKLine("sale", D("100.99"), D("20.20"))])["6"] == 100
    assert not vat.uk_registration_required(D(90000)) and vat.uk_registration_required(D(90001))
    assert vat.uk_registration_required(D(10000), next_30_days=D(95000))


def test_gstin_checksum():
    assert gst.gstin_valid("27AAPFU0939F1ZV")
    assert not gst.gstin_valid("27AAPFU0939F1ZW")
    assert not gst.gstin_valid("27AAPFU0939F1Z")


def test_fy_and_irn():
    assert gst.fy(date(2026, 3, 31)) == "2025-26" and gst.fy(date(2026, 4, 1)) == "2026-27"
    a = gst.irn("27AAPFU0939F1ZV", date(2026, 9, 4), "INV", "A1")
    assert len(a) == 64 and a != gst.irn("27AAPFU0939F1ZV", date(2026, 9, 4), "CRN", "A1")
    assert a == gst.irn("27AAPFU0939F1ZV", date(2026, 10, 30), "INV", "A1")   # same FY


def test_split_and_thresholds():
    g = "27AAPFU0939F1ZV"
    assert gst.split(g, "27", D(1000), D("0.18")) == {"CGST": D("90.00"), "SGST": D("90.00"),
                                                     "IGST": D(0)}
    assert gst.split(g, "29", D(1000), D("0.18"))["IGST"] == D("180.00")
    assert gst.einvoice_required(D(50000001)) and not gst.einvoice_required(D(50000000))
    assert gst.eway_bill_required(D(50001)) and not gst.eway_bill_required(D(49560))


def test_itc_utilisation_rule_88a():
    L = {"IGST": D(100), "CGST": D(50), "SGST": D(50)}
    C = {"IGST": D(120), "CGST": D(60), "SGST": D(10)}
    steps, cash, left = gst.utilise(L, C)
    assert steps[0] == ("IGST", "IGST", D(100))
    assert cash == {"IGST": 0, "CGST": 0, "SGST": D(20)} and left["CGST"] == D(10)
    _, naive_cash, _ = gst.utilise(L, C, strategy="cgst_first")
    assert naive_cash["SGST"] == D(40)
    # CGST credit never pays SGST
    _, cash2, _ = gst.utilise({"SGST": D(10)}, {"CGST": D(50)})
    assert cash2["SGST"] == D(10)


def test_gstr2b_reconciliation():
    from chapters.ch11_indirect_tax.india_gst import run
    out_tax, rows, itc, cash, left = run(verbose=False)
    status = {r.number: r.status for r in rows}
    assert status == {"SPL-7781": "MATCHED", "TF/2209": "MISMATCH", "MC-0912": "MATCHED",
                      "K-55613": "MISSING_IN_2B", "MC-0935": "MISSING_IN_BOOKS"}
    assert itc == {"IGST": D(216720), "CGST": D(82440), "SGST": D(82440)}
    assert cash["IGST"] == D("211680.00") and cash["CGST"] == D("51840.00")


def test_invoice_number_normalisation():
    g = "27AAPFU0939F1ZV"
    a = [gst.Invoice(g, "inv 0042", date(2026, 9, 1), D(100), igst=D(18))]
    b = [gst.Invoice(g, "INV0042", date(2026, 9, 1), D(100), igst=D(18))]
    assert gst.reconcile(a, b)[0].status == "MATCHED"


def test_bas():
    r = bas.simpler_bas([bas.Txn("sale", D("11000.50")), bas.Txn("sale", D(2200), taxable=False),
                         bas.Txn("purchase", D("5500.00"))])
    assert r["G1"] == 13200 and r["1A"] == 1000 and r["1B"] == 500 and r["net"] == 500
    assert bas.due_date(2026, 2) == date(2027, 2, 28) and bas.due_date(2026, 4) == date(2027, 7, 28)


@pytest.mark.parametrize("s,i,p,expected", [
    ((2025, 9, 15), (2025, 9, 25), (2025, 10, 5), "0.18"),   # 2 of 3 after: new
    ((2025, 9, 15), (2025, 9, 18), (2025, 10, 5), "0.28"),   # invoiced before: old
    ((2025, 9, 15), (2025, 9, 25), (2025, 9, 10), "0.28"),   # paid before: old
    ((2025, 9, 25), (2025, 9, 18), (2025, 9, 19), "0.28"),   # supplied after, both before: old
    ((2025, 9, 25), (2025, 9, 18), (2025, 10, 5), "0.18"),
    ((2025, 9, 25), (2025, 9, 26), (2025, 9, 10), "0.18"),
])
def test_rate_change_section_14(s, i, p, expected):
    rate, _ = gst.rate_on_change(date(*s), date(*i), date(*p), date(2025, 9, 22),
                                 D("0.28"), D("0.18"))
    assert rate == D(expected)


def test_determination_record_reperform():
    from levy.indirect.record import DeterminationRecord, reperform

    def engine(inp):
        d = st.determine(st.Line(inp["desc"], D(inp["amount"]), inp["cat"]), "IN", {"IN"},
                         store_state="IN")
        return {"taxable": d.taxable, "tax": str(d.tax), "reason": d.reason}

    inp = {"desc": "slice", "amount": "5.25", "cat": "bakery_item"}
    rec = DeterminationRecord("88123", 2, inp, engine(inp), ["till:fork=no"])
    assert reperform(rec.to_json(), engine) == []
    changed = lambda i: {**engine(i), "tax": "0.37"}
    diff = reperform(rec.to_json(), changed)
    assert len(diff) == 1 and diff[0].startswith("tax:") and "'0.37'" in diff[0]
