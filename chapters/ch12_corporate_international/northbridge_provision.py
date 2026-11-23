"""Northbridge's 2025 income tax provision (ASC 740, simplified) and its rate reconciliation.

Synthetic data, USD. Run from code/:
    python -m chapters.ch12_corporate_international.northbridge_provision
Simplifications (stated in Ch12): state deferred taxes omitted; one FTC basket (foreign
branch); India and Germany at assumed statutory rates with no deferred items; no uncertain
tax positions booked (the transfer-pricing exposure is a judgment for people, see india_tp).
"""
from levy.core.money import D, cents
from levy.corporate.provision import (TempDiff, net_deferred, deferred_expense,
                                      rate_reconciliation)

FED = D("0.21")
US_PRETAX = D(4_100_000)          # Northbridge Inc incl. Leeds branch
BRANCH_PRETAX = D(500_000)        # Leeds branch (taxable in the UK at 25%)
INDIA_PRETAX = D(480_000)
GMBH_PRETAX = D(1_100_000)
UK_RATE, INDIA_RATE, DE_RATE = D("0.25"), D("0.25168"), D("0.30")
STATE_CURRENT = D(140_000)        # Michigan and other states, input
RD_CREDIT = D(120_000)
PERMANENT = {"meals (50% disallowed)": D(60_000), "fines and penalties": D(20_000)}

OPENING = [
    TempDiff("fixed assets", "asset", D(6_000_000), D(4_500_000)),
    TempDiff("accrued bonuses", "liability", D(280_000), D(0)),
    TempDiff("receivables (allowance)", "asset", D(9_850_000), D(10_000_000)),
]
CLOSING = [
    TempDiff("fixed assets", "asset", D(6_300_000), D(3_900_000)),
    TempDiff("accrued bonuses", "liability", D(310_000), D(0)),  # paid 20 Mar 2026
    TempDiff("receivables (allowance)", "asset", D(10_540_000), D(10_800_000)),
]


def us_taxable_income():
    perm = sum(PERMANENT.values())
    timing = {
        "tax depreciation over book": -D(900_000),
        "2025 bonuses accrued, paid after 15 Mar 2026": D(310_000),
        "2024 bonuses paid in 2025": -D(280_000),
        "increase in bad-debt allowance": D(110_000),
    }
    ti = US_PRETAX + perm + sum(timing.values()) - STATE_CURRENT
    return ti, perm, timing


def run(verbose=True):
    ti, perm, timing = us_taxable_income()
    pre_credit = ti * FED
    uk_tax = BRANCH_PRETAX * UK_RATE
    ftc_limit = pre_credit * BRANCH_PRETAX / ti
    ftc = min(uk_tax, ftc_limit)
    excess_ftc = uk_tax - ftc          # carryforward; full valuation allowance (judgment)
    fed_current = pre_credit - ftc - RD_CREDIT
    fed_deferred = deferred_expense(OPENING, CLOSING, FED)
    india = INDIA_PRETAX * INDIA_RATE
    gmbh = GMBH_PRETAX * DE_RATE
    total = fed_current + fed_deferred + STATE_CURRENT + uk_tax + india + gmbh
    pretax = US_PRETAX + INDIA_PRETAX + GMBH_PRETAX
    items = [
        ("State taxes, net of federal benefit", STATE_CURRENT * (1 - FED)),
        ("India rate differential", INDIA_PRETAX * (INDIA_RATE - FED)),
        ("Germany rate differential", GMBH_PRETAX * (DE_RATE - FED)),
        ("UK branch tax not creditable (VA on FTC c/f)", excess_ftc),
        ("Research credit", -RD_CREDIT),
        ("Nondeductible meals and penalties", perm * FED),
    ]
    rec = rate_reconciliation(pretax, FED, items, total)
    res = {"taxable income": ti, "federal before credits": pre_credit, "FTC": ftc,
           "excess FTC (VA)": excess_ftc, "federal current": fed_current,
           "federal deferred": fed_deferred, "state current": STATE_CURRENT,
           "UK current": uk_tax, "India current": india, "Germany current": gmbh,
           "total": total, "pretax": pretax, "rec": rec,
           "closing deferred": net_deferred(CLOSING, FED)}
    if verbose:
        print(f"US taxable income        {ti:>14,.0f}")
        for k in ("federal before credits", "FTC", "excess FTC (VA)", "federal current",
                  "federal deferred", "state current", "UK current", "India current",
                  "Germany current", "total"):
            print(f"{k:<24} {cents(res[k]):>14,}")
        print(f"\nRate reconciliation (pretax {pretax:,.0f})")
        for label, amt, pct in rec["rows"]:
            print(f"  {label:<46} {cents(amt):>13,} {pct * 100:6.2f}%")
        print(f"  {'Total tax expense':<46} {cents(total):>13,} "
              f"{rec['effective rate'] * 100:6.2f}%")
        print(f"  Unexplained: {cents(rec['unexplained'])}")
    return res


if __name__ == "__main__":
    run()
