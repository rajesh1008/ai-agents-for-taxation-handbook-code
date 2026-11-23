"""Northbridge India's transfer-pricing benchmark for FY 2025-26 (Income-tax Act, 1961).

Northbridge India provides engineering and contract-manufacturing services to the group and is
the tested party; the method is TNMM with net cost plus (operating profit / operating cost) as
the profit level indicator. Nine comparables (synthetic margins, %). Run from code/:
    python -m chapters.ch12_corporate_international.india_tp
"""
from levy.core.money import D
from levy.corporate.tp import india_range, us_range, adjustment

COMPARABLES = [D(x) for x in
               "6.8 8.9 9.7 10.4 11.2 12.5 13.1 14.6 17.3".split()]   # NCP %, sorted
OPERATING_COST = D(420_000_000)     # Rs 42 crore
TESTED_NCP = D("8.2")               # % actually earned
INDIA_RATE = D("0.25168")


def run(verbose=True):
    ind = india_range(COMPARABLES)
    us = us_range(COMPARABLES)
    adj = adjustment(TESTED_NCP / 100, {k: v / 100 for k, v in ind.items()}, OPERATING_COST)
    tax = (adj["adjustment"] * INDIA_RATE).quantize(D("1"))
    if verbose:
        print(f"India range (35th-65th): {ind['low']}% to {ind['high']}%, "
              f"median {ind['median']}%")
        print(f"US interquartile range:  {us['low']}% to {us['high']}%, "
              f"median {us['median']}%")
        print(f"Tested NCP {TESTED_NCP}%: in India range? {adj['in range']}")
        print(f"Adjustment to median: Rs {adj['adjustment']:,.0f}; tax at 25.168%: "
              f"Rs {tax:,}")
    return {"india": ind, "us": us, "adj": adj, "tax": tax}


if __name__ == "__main__":
    run()
