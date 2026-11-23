from datetime import date

import pytest

from levy.core.money import D
from levy.entities import qbi
from levy.entities.compare import Assumptions, compare
from levy.entities.estimates import due_dates, instalments, required_annual
from levy.entities.forms import Entity, due_date, return_for
from levy.entities.k1 import Holding, partnership, per_share_per_day, s_corp_stock_basis
from levy.entities.selfemp import home_office_simplified, se_tax, sep_max, solo_401k_max
from levy.rules.ty2025 import OutOfScope


def test_se_tax_hand_worked():
    tax, half = se_tax(D(67292))
    # 67,292 x 0.9235 = 62,144.16; x 15.3% = 9,508.06
    assert tax == D("9508.06") and half == D("4754.03")


def test_se_tax_wage_base_and_floor():
    tax, _ = se_tax(D(250000))
    ne = D(250000) * D("0.9235")
    assert tax == (D(176100) * D("0.124") + ne * D("0.029")).quantize(D("0.01"))
    assert se_tax(D(420))[0] == 0          # net earnings 387.87 < 400
    w2 = se_tax(D(100000), w2_ss_wages=D(176100))[0]
    assert w2 == (D(100000) * D("0.9235") * D("0.029")).quantize(D("0.01"))


def test_home_office_simplified_caps():
    assert home_office_simplified(180, D(50000)) == 900
    assert home_office_simplified(450, D(50000)) == 1500
    assert home_office_simplified(300, D(700)) == 700


def test_retirement_limits():
    assert sep_max(D(67292)) == 12508
    assert solo_401k_max(D(67292), age=41) == 36008
    assert sep_max(D(1000000)) == 70000


def test_qbi_below_threshold_and_scope():
    assert qbi.deduction(D(62538), D(72238)) == 12508
    assert qbi.deduction(D(50000), D(30000), D(5000)) == 5000    # taxable income limit
    with pytest.raises(OutOfScope):
        qbi.deduction(D(500000), D(400000))
    assert qbi.deduction(D(1500), D(40000), year=2026) == 400       # 2026 minimum


def test_entity_compare_ranks():
    a = Assumptions(spouse_wages=D(41200), ctc_children=1, salary=D(48000))
    r = compare(D(67292), a)
    assert r["sole proprietor"]["total"] == 13998
    assert r["S corporation"]["total"] == 15516
    assert r["C corporation"]["total"] == 17466
    a = Assumptions(spouse_wages=D(41200), ctc_children=1, salary=D(55000))
    r = compare(D(120000), a)
    assert r["S corporation"]["total"] < r["sole proprietor"]["total"]


def test_s_corp_basis_ordering():
    k = {"1 ordinary": D(72557), "4 interest": D(312), "11 sec 179": D(38900),
         "12a charity": D(2500), "16c nondeductible": D(1350), "16d distributions": D(37720)}
    b = s_corp_stock_basis(D(48000), k)
    assert b.closing == D(40399) and b.gain_on_distribution == 0 and b.suspended_losses == 0
    small = s_corp_stock_basis(D(0), {"1 ordinary": D(10000), "16d distributions": D(15000),
                                      "11 sec 179": D(4000)})
    assert small.gain_on_distribution == 5000 and small.suspended_losses == 4000


def test_per_share_per_day_totals():
    items = {"1 ordinary": D(72557), "4 interest": D(312)}
    out = per_share_per_day(items, [Holding("M", 100, date(2025, 1, 1), date(2025, 9, 30)),
                                    Holding("M", 80, date(2025, 10, 1), date(2025, 12, 31)),
                                    Holding("T", 20, date(2025, 10, 1), date(2025, 12, 31))])
    assert out["T"]["1 ordinary"] == 3658
    assert out["M"]["1 ordinary"] + out["T"]["1 ordinary"] == 72557


def test_partnership_guaranteed_payment():
    k = partnership(D(150000), {"I": D(48000)}, {"T": D("0.6"), "I": D("0.4")})
    assert k["T"]["1 ordinary"] == 61200 and k["I"]["14a SE earnings"] == 88800
    with pytest.raises(ValueError):
        partnership(D(1), {}, {"T": D("0.5"), "I": D("0.4")})


def test_estimates():
    assert due_dates(2026) == [date(2026, 4, 15), date(2026, 6, 15), date(2026, 9, 15),
                               date(2027, 1, 15)]
    assert required_annual(D(15200), D(13998), D(103738)) == (13680, "90% of current-year tax")
    assert required_annual(D(30000), D(20000), D(200000))[0] == 22000     # 110%
    assert sum(a for _, a in instalments(D(13680), D(2900), 2026)) == 10780


@pytest.mark.parametrize("e,form", [
    (Entity("a", "llc", 1), "1040 Schedule C (disregarded)"),
    (Entity("b", "llc", 1, elected_2553_s=True), "1120-S"),
    (Entity("c", "llc", 2), "1065"),
    (Entity("d", "llc", 2, elected_8832_corp=True), "1120"),
    (Entity("g", "llc", 2, community_property_spouses=True), "1040 Schedule C (disregarded)"),
    (Entity("h", "llc", 1, owner_type="corporation"), "owner's 1120 (disregarded)"),
    (Entity("i", "exempt", gross_receipts=D(180000), total_assets=D(300000)), "990-EZ"),
    (Entity("j", "exempt", gross_receipts=D(180000), total_assets=D(600000)), "990"),
])
def test_return_for(e, form):
    assert return_for(e) == form


def test_due_dates_weekend():
    assert due_date("1120-S") == date(2026, 3, 16)      # 15 March 2026 is a Sunday
    assert due_date("1120") == date(2026, 4, 15)


def test_maya_qbi_uses_k1_net_of_section_179():
    from chapters.ch10_business_returns.lakeview_k1 import maya_1040
    m = maya_1040()
    assert m["Sch E nonpassive"] == 33657
    assert m["AGI"] == 103809 and m["QBI deduction"] == 6731
    assert m["taxable income"] == 81328 and m["tax"] == 12806
