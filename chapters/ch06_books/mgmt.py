"""Management accounting clients ask about (Chapter 6): ratios, CVP, NPV/IRR, ABC.

Run from code/:  python -m chapters.ch06_books.mgmt
"""
from decimal import Decimal
from levy.core.money import D, cents


def ratios(pl, bs, current_assets, current_liabs):
    ni, rev = pl["net_income"], pl["total_income"]
    return {
        "gross_margin": cents((rev - pl["cogs"]) / rev * 100),
        "net_margin": cents(ni / rev * 100),
        "current_ratio": cents(D(current_assets) / D(current_liabs)),
        "return_on_assets": cents(ni / bs["total_assets"] * 100),
    }


def breakeven_units(fixed, price, variable):
    """Cost-volume-profit: units needed to cover fixed costs."""
    cm = D(price) - D(variable)
    if cm <= 0:
        raise ValueError("price must exceed variable cost")
    return D(fixed) / cm


def npv(rate, flows):
    """flows[0] is today (usually negative), flows[t] at the end of year t."""
    r = D(rate)
    return sum((D(cf) / (1 + r) ** t for t, cf in enumerate(flows)), D(0))


def irr(flows, lo="-0.99", hi="1.0", tol="0.0000001"):
    """Bisection IRR; requires one sign change in NPV between lo and hi."""
    lo, hi, tol = D(lo), D(hi), D(tol)
    f_lo, f_hi = npv(lo, flows), npv(hi, flows)
    if f_lo * f_hi > 0:
        raise ValueError("IRR not bracketed")
    for _ in range(200):
        mid = (lo + hi) / 2
        f_mid = npv(mid, flows)
        if abs(f_mid) < tol:
            break
        if f_lo * f_mid < 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return mid


def abc_cost(activities, usage):
    """Activity-based costing: activities {name: (pool $, driver total)}, usage {name: driver units}."""
    total = D(0)
    for name, (pool, driver_total) in activities.items():
        total += D(pool) / D(driver_total) * D(usage.get(name, 0))
    return cents(total)


def main():
    # CVP: a third shop with $118,000 fixed costs a year; average ticket $11.40,
    # variable cost (ingredients, packaging, card fees, hourly labour) $6.95
    be = breakeven_units("118000", "11.40", "6.95")
    print(f"Break-even tickets per year: {be:,.0f}  (per day over 360 days: {be / 360:,.0f})")
    # Capital budgeting: second deck oven $41,500; adds $14,200 a year of
    # contribution for 6 years; $3,000 salvage; 9% hurdle rate
    flows = [D("-41500")] + [D("14200")] * 5 + [D("17200")]
    print(f"NPV at 9%: {cents(npv('0.09', flows)):,}   IRR: {irr(flows) * 100:.2f}%")
    # ABC: what does the Mulberry Cafe wholesale account really cost to serve?
    activities = {"deliveries": ("21600", "720"), "custom orders": ("9000", "300"),
                  "invoicing": ("4800", "960")}
    usage = {"deliveries": 104, "custom orders": 26, "invoicing": 52}
    print("Mulberry Cafe cost to serve (ABC):", f"{abc_cost(activities, usage):,}")


if __name__ == "__main__":
    main()
