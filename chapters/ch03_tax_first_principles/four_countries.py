"""Chapter 3 thought experiment in code: one freelancer, four countries.

Income tax ONLY, on an already-computed taxable income, for one
year in each place. Social contributions (US self-employment tax,
UK Class 4 NICs), state taxes, surcharges and low-income offsets
are deliberately out of scope and listed in the output.
Sources (checked 15 Nov 2026 IST):
 US  Rev. Proc. 2024-40 Table 3 (TY2025, single)
 IN  Union Budget 2025-26 (PIB, 1 Feb 2025): new regime FY2025-26,
     s.87A rebate up to Rs 60,000 for income up to Rs 12 lakh, 4% cess
 UK  GOV.UK rates 2025-26 (England, Wales, NI): PA 12,570 tapered
     above 100,000; basic 37,700; higher to 125,140; additional 45%
 AU  ATO resident rates 2025-26; Medicare levy 2%
"""
from decimal import Decimal
from levy.core.money import D, ZERO, whole_dollars
from levy.core.schedule import Schedule, bands

US_2025_SINGLE = Schedule("US TY2025 single", "$", bands(
    (11925, ".10"), (48475, ".12"), (103350, ".22"), (197300, ".24"),
    (250525, ".32"), (626350, ".35"), (None, ".37")),
    "Rev. Proc. 2024-40 s.2.01 Table 3")
IN_NEW_FY2526 = Schedule("India new regime FY2025-26", "Rs ", bands(
    (400000, "0"), (800000, ".05"), (1200000, ".10"),
    (1600000, ".15"), (2000000, ".20"), (2400000, ".25"),
    (None, ".30")), "Union Budget 2025-26")
AU_RES_2526 = Schedule("Australia resident 2025-26", "A$", bands(
    (18200, "0"), (45000, ".16"), (135000, ".30"), (190000, ".37"),
    (None, ".45")), "ATO resident tax rates 2025-26")


def us_income_tax(taxable):
    # Rate schedule only; under $100,000 the 1040 Tax Table applies
    # (see levy.rules.ty2025.regular_tax for the exact rule).
    return US_2025_SINGLE.tax(taxable)


def india_new_regime_tax(total_income):
    t = D(total_income)
    if t > 5000000:
        raise ValueError("surcharge applies above Rs 50 lakh: out of scope")
    slab = IN_NEW_FY2526.tax(t)
    if t <= 1200000:
        after_rebate = ZERO                      # s.87A: up to Rs 60,000
    else:
        after_rebate = min(slab, t - 1200000)    # marginal relief
    return after_rebate * D("1.04")              # health and education cess


def uk_income_tax(adjusted_net_income):
    ani = D(adjusted_net_income)
    pa = max(ZERO, D(12570) - max(ZERO, ani - 100000) / 2)
    taxable = max(ZERO, ani - pa)
    basic = min(taxable, D(37700))
    higher = min(max(ZERO, taxable - 37700), D(125140) - 37700)
    additional = max(ZERO, taxable - 125140)
    return basic * D(".20") + higher * D(".40") + additional * D(".45")


def australia_tax(taxable, medicare=True):
    t = D(taxable)
    return AU_RES_2526.tax(t) + (t * D(".02") if medicare else ZERO)


if __name__ == "__main__":
    rows = [("US (single)", "$", 80000, us_income_tax(80000)),
            ("India (new regime)", "Rs ", 1800000,
             india_new_regime_tax(1800000)),
            ("UK (rUK)", "GBP ", 60000, uk_income_tax(60000)),
            ("Australia (resident)", "A$", 95000, australia_tax(95000))]
    for name, cur, base, tax in rows:
        print(f"{name:20} base {cur}{base:,}  tax {cur}{tax:,.2f}"
              f"  avg {tax / base * 100:.1f}%")
    print("Not included: US SE tax and state tax; UK Class 4 NICs;")
    print("  India surcharge; AU offsets and Medicare thresholds.")
