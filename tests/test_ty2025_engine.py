"""Hand-checked worked examples for the TY2025 engine (each one is worked in the book)."""
import pytest
from levy.core.money import D
from levy.core.models import TaxpayerCase, FilingStatus as FS, W2, Form1099DIV, Dependent
from levy.rules.ty2025 import compute, regular_tax, tax_table_row, rate_schedule_tax, OutOfScope


def case(st, wages, wh="0", kids=(), others=(), divs=None, age=40):
    deps = [Dependent("K", a) for a in kids] + [Dependent("O", a) for a in others]
    return TaxpayerCase("T", 2025, st, age, 40 if st == FS.MFJ else None,
                        w2s=[W2("E", D(wages), D(wh))], dividends=divs or [], dependents=deps)


def test_tax_table_rows():
    assert tax_table_row(D(3)) == (0, 5)
    assert tax_table_row(D(2990)) == (2975, 3000)
    assert tax_table_row(D(44250)) == (44250, 44300)
    assert tax_table_row(D("44299.99")) == (44250, 44300)


def test_table_vs_schedule_single_44250():
    # Ch.1 worked example: schedule says 5,071.50 at 44,250; the Tax Table says 5,075.
    assert rate_schedule_tax(D(44250), FS.SINGLE) == D("5071.50")
    assert regular_tax(D(44250), FS.SINGLE) == D(5075)


def test_schedule_used_from_100k():
    assert regular_tax(D(120000), FS.MFJ) == D(16228)


def test_single_60k():
    r = compute(case(FS.SINGLE, "60000", "5500"))
    assert (r.taxable_income, r.tax, r.refund) == (D(44250), D(5075), D(425))


def test_hoh_low_income_actc():
    r = compute(case(FS.HOH, "20000", "300", kids=[6]))
    assert r.tax == 0 and r.ctc_odc_nonrefundable == 0 and r.actc_refundable == D(1700)
    assert r.refund == D(2000)


def test_mfj_two_kids():
    r = compute(case(FS.MFJ, "120000", "9000", kids=[4, 9]))
    assert r.taxable_income == D(88500) and r.tax == D(10146)
    assert r.ctc_odc_nonrefundable == D(4400) and r.total_tax == D(5746)


def test_phaseout_rounds_up_to_next_thousand():
    r = compute(case(FS.MFJ, "410500", "0", kids=[10]))
    assert r.ctc_odc_nonrefundable == D(1650)


def test_qualified_dividends_zero_bracket():
    r = compute(case(FS.SINGLE, "40000", divs=[Form1099DIV("F", D(5000), D(5000))]))
    assert r.taxable_income == D(29250) and r.tax == D(2675)


def test_other_dependent_17():
    r = compute(case(FS.MFJ, "80000", kids=[], others=[17]))
    assert r.ctc_odc_nonrefundable == D(500) and r.actc_refundable == 0


def test_out_of_scope_refuses():
    with pytest.raises(OutOfScope):
        compute(case(FS.SINGLE, "50000", age=66))
    with pytest.raises(OutOfScope):
        compute(case(FS.HOH, "50000", kids=[1, 2, 3]))


def test_float_money_refused():
    with pytest.raises(TypeError):
        D(0.1)


def test_round_lines_before_adding_lines():
    # Wages 83,896.40 and interest 1,881.50: line 1 = 83,896, line 2b = 1,882, total income = 85,778.
    from levy.core.models import Form1099INT
    c = case(FS.SINGLE, "83896.40")
    c.interest = [Form1099INT("B", D("1881.50"))]
    assert compute(c).total_income == D(85778)
