"""Darnell Price (Lakeview Bakery), 2025 return: head of household with one child, EIC and ACTC.
Synthetic. Shows how one month of residency changes filing status, EIC and CTC.

Run from code/:  python -m chapters.ch09_individual_return.darnell
"""
from levy.core.money import D
from levy.core.models import FilingStatus as FS, Dependent
from levy.individual.facts import Household, W2Full
from levy.individual.return1040 import compute

KEYS = ["1a wages", "2b taxable interest", "11 AGI", "12 deduction", "15 taxable income",
        "16 tax", "19 CTC/ODC", "22 tax after credits", "24 total tax", "25a W-2 withholding",
        "27 earned income credit", "28 additional child tax credit", "33 total payments",
        "34 overpaid", "37 amount you owe"]


def household(months=7) -> Household:
    w2 = W2Full("Lakeview Bakery Inc", "primary", D("31850.00"), D("0.00"),
                D("31850.00"), D("461.83"), D("955.50"), D("506.42"))
    return Household("PRICE-2025", FS.HOH if months > 6 else FS.SINGLE, 29, None, [w2],
                     interest=D("62.00"),
                     # at six months or less Kiara is her mother's qualifying child (custodial
                     # parent), so she is not Darnell's dependent at all, not even for the $500 ODC
                     dependents=[Dependent("Kiara", 7, months_lived_with_taxpayer=months)]
                     if months > 6 else [])


def run(verbose=True):
    out = {}
    for m in (7, 6):
        r = compute(household(m))
        out[m] = r
        if verbose:
            print(f"\nKiara lives with Darnell {m} months -> "
                  f"{'head of household' if m > 6 else 'single'}")
            for k in KEYS:
                print(f"  {k:<34} {r.lines[k]:>8}")
            print("  EIC trace:", [t for t in r.trace if "EIC" in t][0]["EIC"] or "no child claimed")
    return out


if __name__ == "__main__":
    run()
