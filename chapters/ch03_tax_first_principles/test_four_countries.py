from decimal import Decimal as D
from chapters.ch03_tax_first_principles.four_countries import (
    us_income_tax, india_new_regime_tax, uk_income_tax, australia_tax)


def test_us_schedule_matches_rev_proc_breakpoint():
    assert us_income_tax(48475) == D("5578.50")   # Table 3 anchor


def test_india_zero_up_to_12_lakh_and_marginal_relief():
    assert india_new_regime_tax(1200000) == 0
    # 12,10,000: slab tax 61,500 but relief caps at 10,000 (+4% cess)
    assert india_new_regime_tax(1210000) == D("10400.00")
    # 18,00,000: 20,000 + 40,000 + 60,000 + 40,000 = 1,60,000; +4%
    assert india_new_regime_tax(1800000) == D("166400.00")


def test_uk_personal_allowance_taper():
    assert uk_income_tax(12570) == 0
    assert uk_income_tax(50270) == D("7540.00")
    # 110,000: PA 7,570; taxable 102,430: 7,540 + 40% x 64,730
    assert uk_income_tax(110000) == D("33432.00")


def test_australia_anchor_and_medicare():
    assert australia_tax(45000, medicare=False) == D("4288.00")
    assert australia_tax(95000) == D("19288.00") + D("1900.00")
