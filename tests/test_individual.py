from datetime import date

import pytest

from levy.core.money import D
from levy.individual import basis, eitc, return1040
from levy.individual.facts import Lot1099B, VestRecord, BasisRecord
from levy.individual.interview import gaps
from chapters.ch09_individual_return.carters import household


@pytest.fixture
def carters():
    return household()


def test_carters_owe_1388_matching_chapter_1(carters):
    r = return1040.compute(carters).lines
    assert r["11 AGI"] == 312719
    assert r["15 taxable income"] == 281219
    assert r["24 total tax"] == 46207
    assert r["37 amount you owe"] == 1388


def test_carters_standard_beats_itemized_and_credits(carters):
    r = return1040.compute(carters).lines
    assert r["Sch A total"] == 29242 and r["12 deduction"] == 31500
    assert r["19 CTC/ODC"] == 4900                     # 2 x 2,200 + 500 for Noah (17)
    assert r["Sch 3 line 2 dependent care"] == 600     # 20% x 3,000 cap, one child
    assert r["Sch 3 line 5b energy"] == 2000           # heat pump cap


def test_medicare_and_niit(carters):
    r = return1040.compute(carters).lines
    assert r["Sch 2 line 11 additional Medicare (8959)"] == 751   # 0.9% x 83,410
    assert r["Sch 2 line 12 NIIT (8960)"] == 426                  # 3.8% x 11,209
    assert r["25c other withholding (8959)"] == 58


def test_rsu_basis_repair_removes_double_count(carters):
    lines = basis.repair(carters.sales, carters.vests, carters.basis_records)
    rsu = [x for x in lines if x.description.startswith("RSU")]
    assert sum(-x.adjustment for x in rsu) == D("38410.00")
    assert all(x.box == "A" and x.code == "B" for x in rsu)
    assert sum(x.gain for x in rsu) == D("2219.00")


def test_digital_asset_long_term_box_k(carters):
    btc = [x for x in basis.repair(carters.sales, carters.vests, carters.basis_records) if x.description.startswith("BTC")]
    assert {x.box for x in btc} == {"K"}
    assert sum(x.gain for x in btc) == D("4890.00")


def test_missing_basis_is_a_gap_not_zero(carters):
    carters.basis_records = []
    with pytest.raises(basis.BasisGap):
        basis.repair(carters.sales, carters.vests, carters.basis_records)


def test_suspended_passive_loss_absorbs_rental_income(carters):
    e = return1040.schedule_e(carters.rentals[0], 2025, D(312719))
    assert e.allowed == 0 and e.carryforward == D(2459)


def test_macrs_mid_month_full_year():
    assert return1040.macrs_residential(D(212000), date(2019, 6, 1), 2025) == D(7709)


def test_interview_finds_gaps(carters):
    carters.vests, carters.basis_records, carters.heat_pump_qmid = [], [], ""
    facts = {g.fact for g in gaps(carters)}
    assert "RSU vest records" in facts
    assert "basis of BTC 0.12" in facts and "heat pump QMID" in facts
    assert "Noah date of birth" in facts


def test_interview_quiet_when_facts_present(carters):
    facts = {g.fact for g in gaps(carters, have_prior_year_return=True, county_on_jan1="Hamilton")}
    assert facts == {"Noah date of birth", "care provider"}


@pytest.mark.parametrize("status,ei,agi,inv,kids,want", [
    ("hoh", 24000, 24000, 100, 2, 7010),      # phase-out begun
    ("mfj", 64000, 64000, 0, 2, 85),          # near the end
    ("single", 12000, 12000, 0, 1, 4089),     # phase-in: 34% x 12,025 = 4,088.50
])
def test_eitc_amounts(status, ei, agi, inv, kids, want):
    ch = tuple(eitc.Child(f"c{i}", 5) for i in range(kids))
    got, _ = eitc.amount(eitc.Claim(status, D(ei), D(agi), D(inv), 30, children=ch))
    assert got == want


def test_eitc_investment_income_limit():
    k = eitc.Claim("mfj", D(30000), D(42000), D(11951), 40, 40, children=(eitc.Child("a", 3),))
    assert eitc.amount(k)[0] == 0


def test_eitc_no_child_age_band():
    assert eitc.amount(eitc.Claim("single", D(9000), D(9000), D(0), 24))[0] == 0
    assert eitc.amount(eitc.Claim("single", D(9000), D(9000), D(0), 25))[0] == 649


def test_eitc_child_tests():
    assert not eitc.qualifying(eitc.Child("x", 20))[0]
    assert eitc.qualifying(eitc.Child("x", 22, student=True))[0]
    assert not eitc.qualifying(eitc.Child("x", 5, months_with_taxpayer=6))[0]


# Rows of the 2025 EIC Table (Form 1040 instructions), checked 15 Nov 2026 IST:
# (status, income at the start of the band, children, table amount)
EIC_TABLE_ROWS = [
    ("single", 8450, 1, 2882), ("single", 12700, 1, 4328), ("single", 12650, 1, 4310),
    ("single", 23350, 1, 4324), ("single", 31900, 1, 2958), ("mfj", 31900, 1, 4095),
    ("single", 31900, 2, 5346), ("single", 31900, 3, 6240), ("mfj", 31900, 3, 7740),
    ("single", 17850, 2, 7152), ("mfj", 30450, 1, 4328), ("single", 30450, 1, 3189),
    ("single", 10600, 0, 649), ("single", 10650, 0, 645), ("mfj", 17850, 0, 638),
    ("single", 23350, 3, 8041),
]


@pytest.mark.parametrize("status,lo,kids,want", EIC_TABLE_ROWS)
def test_eitc_matches_irs_table(status, lo, kids, want):
    ch = tuple(eitc.Child(f"c{i}", 5) for i in range(kids))
    x = D(lo + 10)
    got, _ = eitc.amount(eitc.Claim(status, x, x, D(0), 30, 30, children=ch))
    assert got == want


def test_darnell_seven_months_hoh_eic_actc():
    from chapters.ch09_individual_return.darnell import household as darnell
    r = return1040.compute(darnell(7)).lines
    assert r["12 deduction"] == 23625 and r["16 tax"] == 828
    assert r["19 CTC/ODC"] == 828
    assert r["27 earned income credit"] == 2958      # IRS EIC Table row 31,900-31,950
    assert r["28 additional child tax credit"] == 1372
    assert r["34 overpaid"] == 4330


def test_darnell_six_months_loses_everything():
    from chapters.ch09_individual_return.darnell import household as darnell
    r = return1040.compute(darnell(6)).lines
    assert r["12 deduction"] == 15750
    assert r["27 earned income credit"] == 0 and r["28 additional child tax credit"] == 0
    assert r["37 amount you owe"] == 1703


def test_carters_no_eic_no_actc(carters):
    r = return1040.compute(carters).lines
    assert r["27 earned income credit"] == 0
    assert r["28 additional child tax credit"] == 0
