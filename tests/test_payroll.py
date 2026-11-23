from datetime import date, datetime, timedelta

import pytest

from levy.core.money import D
from levy.payroll.us import W4, Employee, fit_withholding, gross_to_net, OutOfScope
from levy.payroll import india
from levy.payroll.info_returns import Vendor, Payment, determine, tin_ok, threshold
from levy.arap.ageing import OpenItem, ageing, bucket
from levy.arap.match import POLine, Receipt, InvoiceLine, Bill, three_way, duplicates, norm_invoice
from levy.arap.vendor_change import ChangeRequest, ControlError, S, bec_signals


# ---------- federal withholding: Pub 15-T 2026 Worksheet 1A by hand ----------
def test_fit_single_biweekly_matches_hand_worksheet():
    # 2686.15 x 26 = 69,839.90; less 8,600 = 61,239.90; 5,800 + 22% x 3,339.90 = 6,534.778; /26
    assert fit_withholding(D("2686.15"), 26, W4("single")) == D("251.34")


def test_fit_mfj_with_credits_and_extra():
    # 3000 x 26 = 78,000 - 12,900 = 65,100 -> 2,480 + 12% x 21,000 = 5,000 /26 = 192.31
    # credits 4,400/26 = 169.23 -> 23.08; plus 10 extra
    w = W4("mfj", step3_credits=D(4400), step4c_extra=D(10))
    assert fit_withholding(D(3000), 26, w) == D("33.08")


def test_fit_checkbox_table_and_floor():
    assert fit_withholding(D(200), 26, W4("single")) == D("0.00")
    # checkbox: 1000 x 26 = 26,000 (no 1g) -> 620 + 12% x 11,750 = 2,030 /26 = 78.08
    assert fit_withholding(D(1000), 26, W4("single", step2_checked=True)) == D("78.08")


def test_fit_refuses_unknown_status():
    with pytest.raises(OutOfScope):
        fit_withholding(D(1000), 26, W4("qss"))


def test_ss_wage_base_and_additional_medicare():
    e = Employee("X", "High earner", W4("single"))
    pc = gross_to_net(e, D(10000), "biweekly", ytd_wages=D(180000), ytd_futa=D(7000),
                      ytd_suta=D(9500))
    assert pc.lines["Social Security"] == D("279.00")        # 4,500 x 6.2%
    assert pc.lines["Medicare"] == D("145.00")
    assert "Additional Medicare" not in pc.lines            # 190,000 < 200,000
    pc2 = gross_to_net(e, D(10000), "biweekly", ytd_wages=D(195000), ytd_futa=D(7000),
                       ytd_suta=D(9500))
    assert pc2.lines["Social Security"] == D("0.00")
    assert pc2.lines["Additional Medicare"] == D("45.00")   # 5,000 x 0.9%
    assert pc2.employer["Medicare (employer)"] == D("145.00")   # no employer 0.9%


def test_futa_suta_caps_and_401k_not_fica_exempt():
    e = Employee("Y", "New hire", W4("single"), pretax_401k_pct=D("0.05"))
    pc = gross_to_net(e, D(2000), "biweekly", ytd_wages=D(6000), ytd_futa=D(6000), ytd_suta=D(8000))
    assert pc.employer["FUTA"] == D("6.00")          # 1,000 x 0.6%
    assert pc.employer["Indiana SUTA"] == D("37.50")  # 1,500 x 2.5%
    assert pc.lines["Social Security"] == D("124.00")  # on full 2,000
    assert pc.lines["Indiana state"] == D("54.92")   # (1900 - 38.46) x 2.95%


def test_lakeview_register_ties():
    from chapters.ch08_ar_ap_payroll.lakeview_payroll import run
    checks = run(verbose=False)
    assert len(checks) == 11
    for pc in checks:
        assert pc.net + sum(pc.lines.values()) == pc.gross
    assert checks[0].lines["Federal income tax"] == D("251.34")


# ---------- India ----------
def test_india_slab_and_cess():
    t = india.annual_tax(1800000)
    assert t["total_income"] == D(1725000) and t["slab_tax"] == D(145000)
    assert t["tax"] == D(150800)


def test_india_rebate_and_marginal_relief():
    assert india.annual_tax(1275000)["tax"] == D(0)           # 12,00,000 exactly
    t = india.annual_tax(1285000)                             # 12,10,000
    assert t["slab_tax"] == D(61500) and t["tax"] == D(10400)
    with pytest.raises(india.OutOfScope):
        india.annual_tax(6000000)


def test_india_pf_split():
    p = india.pf(60000)
    assert p == {"employee_epf": D(7200), "employer_eps": D(1250),
                 "employer_epf": D(5950), "employer_total": D(7200)}
    assert india.pf(12000)["employer_eps"] == D(1000)       # 12,000 x 8.33% = 999.6


# ---------- information returns ----------
def test_thresholds_and_exclusions():
    assert threshold(2025) == D(600) and threshold(2026) == D(2000)
    v = [Vendor("A", "Ind", "individual", "123-45-6789", "services", True),
         Vendor("B", "Corp", "corporation", "12-3456789", "services", True),
         Vendor("C", "Law PC", "corporation", "12-3456780", "attorney", True),
         Vendor("D", "Card", "individual", "", "services", False)]
    p = [Payment("A", "2026-03-01", "1999.99", "check"), Payment("B", "2026-03-01", "9000", "ach"),
         Payment("C", "2026-03-01", "2000", "check"), Payment("D", "2026-03-01", "5000", "card")]
    r = {x["vendor"]: x for x in determine(v, p, 2026)}
    assert r["Ind"]["form"] is None and r["Corp"]["form"] is None
    assert r["Law PC"]["form"] == "1099-NEC"
    assert r["Card"]["form"] is None and r["Card"]["amount"] == D(0)
    assert tin_ok("123-45-6789") and not tin_ok("000-00-0000") and not tin_ok("12345")


def test_lakeview_1099_changes_between_years():
    from chapters.ch08_ar_ap_payroll.vendors_1099 import run
    res = run(verbose=False)
    f = {y: {r["vendor"][:10]: r["form"] for r in rows} for y, rows in res.items()}
    assert f[2025]["Shine Brig"] == "1099-NEC" and f[2026]["Shine Brig"] is None
    assert f[2025]["Studio Jun"] == "1099-NEC" and f[2026]["Studio Jun"] is None


# ---------- AR / AP ----------
def test_ageing_buckets():
    it = OpenItem("P", "1", date(2026, 1, 1), date(2026, 1, 31), "100")
    assert bucket(it, date(2026, 1, 31)) == "current"
    assert bucket(it, date(2026, 3, 2)) == "1-30"
    assert bucket(it, date(2026, 3, 3)) == "31-60"
    assert bucket(it, date(2026, 6, 1)) == "over 90"
    paid = OpenItem("P", "2", date(2026, 1, 1), date(2026, 1, 31), "50", "50")
    assert "P" in ageing([it, paid], date(2026, 2, 1))
    assert ageing([paid], date(2026, 2, 1)) == {"TOTAL": {b: D(0) for b in
                                                         ["current", "1-30", "31-60", "61-90", "over 90"]}}


def test_three_way_and_duplicates():
    po = [POLine("P1", "x", 10, "5.00")]
    assert three_way(po, [Receipt("P1", "x", 10)], [InvoiceLine("V", "I", "P1", "x", 10, "5.05")]) == []
    exc = three_way(po, [Receipt("P1", "x", 8)], [InvoiceLine("V", "I", "P1", "x", 10, "5.20")])
    assert len(exc) == 2
    assert norm_invoice("INV-00123") == norm_invoice("123") == "123"
    b = [Bill("1", "V", "A-1", date(2026, 1, 1), "10"), Bill("2", "V", "a1", date(2026, 3, 1), "11")]
    assert duplicates(b)[0][2] == "same vendor, same invoice number"


def test_vendor_change_control():
    t = datetime(2026, 8, 18, 9, 0)
    r = ChangeRequest("HMS", "8820", "email", requested_by="ap.clerk", received=t)
    with pytest.raises(ControlError):
        r.approve("julia", t)                       # no callback yet
    with pytest.raises(ControlError):
        r.callback("levy", "1", "1", True, t)       # agent cannot verify
    with pytest.raises(ControlError):
        r.callback("rohan", "2", "1", True, t)      # number from the email
    r.callback("rohan", "1", "1", True, t)
    with pytest.raises(ControlError):
        r.approve("rohan", t)                       # caller cannot approve
    r.approve("julia", t + timedelta(hours=1))
    with pytest.raises(ControlError):
        r.activate(t + timedelta(hours=2))          # cooling-off
    r.activate(t + timedelta(hours=26))
    assert r.state is S.ACTIVE and len(r.log) == 3


def test_bec_signals():
    f = bec_signals("a@harvestmi11supply.com", "x@other.net", {"harvestmillsupply.com"},
                    "Urgent: new bank details, do not call")
    assert any("looks like harvestmillsupply.com" in x for x in f)
    assert any("reply-to" in x for x in f) and any("discourages callback" in x for x in f)
    assert bec_signals("a@harvestmillsupply.com", "", {"harvestmillsupply.com"}, "Invoice attached") == []
