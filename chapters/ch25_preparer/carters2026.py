"""The Carters' TY2026 household (synthetic), prepared the week of 1–5 Mar 2027.

Canon from Ch9/Ch14/Ch15/Ch20–24: James (Tessellate) and Emily (Corwin +
Brightline surprise), three children, duplex at 418 Maple Row, DAF gift of
$12,000 in December 2026, BTC remainder from the 10 Feb 2024 lot.

Run from code/:  python -m chapters.ch25_preparer.carters2026
"""
from datetime import date

from levy.core.money import D
from levy.core.models import FilingStatus as FS, Dependent
from levy.individual.facts import (Household, W2Full, Lot1099B, VestRecord,
                                   BasisRecord, Rental, Itemized)
from levy.prepare.engine2026 import compute
from levy.prepare.state import indiana_it40

# W-2 box 2 withholding (synthetic, set so the return shows a modest balance due)
FED_EMILY_CORWIN = D("9320.00")       # continuity Ch20
FED_EMILY_BRIGHT = D("4820.00")
FED_JAMES = D("29200.00")


def household() -> Household:
    corwin = W2Full("Corwin Pharmaceuticals Inc", "spouse", D("98400.00"),
                    FED_EMILY_CORWIN, D("98400.00"), D("1426.80"),
                    D("2900.00"), D("1082.40"))
    bright = W2Full("Brightline Analytics LLC", "spouse", D("48200.00"),
                    FED_EMILY_BRIGHT, D("48200.00"), D("698.90"),
                    D("1227.70"), D("0.00"))   # no county withholding set up
    james = W2Full("Tessellate Software Inc", "primary", D("195400.00"),
                   FED_JAMES, D("218900.00"), D("3384.05"),
                   D("5760.00"), D("2149.90"),
                   box14={"RSU": D("42100.00")})
    # RSU: March vest 240 sh @ 92.00; September vest 210 sh @ 101.50;
    # sell-to-cover at vest, remainder sold in November.
    sales = [
        Lot1099B("RSU TSL-24 72 sh", date(2026, 3, 13), date(2026, 3, 13),
                 D("6624.00"), D("0"), source="Fidelis Brokerage 1099-B"),
        Lot1099B("RSU TSL-24 168 sh", date(2026, 3, 13), date(2026, 11, 17),
                 D("17808.00"), D("0"), source="Fidelis Brokerage 1099-B"),
        Lot1099B("RSU TSL-25 63 sh", date(2026, 9, 14), date(2026, 9, 14),
                 D("6394.50"), D("0"), source="Fidelis Brokerage 1099-B"),
        Lot1099B("RSU TSL-25 147 sh", date(2026, 9, 14), date(2026, 11, 17),
                 D("16023.00"), D("0"), source="Fidelis Brokerage 1099-B"),
        # Remaining 0.04 BTC of the 10 Feb 2024 0.16 lot (basis 8,280 → 2,070)
        Lot1099B("BTC 0.04", date(2024, 2, 10), date(2026, 6, 20),
                 D("4120.00"), None, form="1099-DA",
                 source="Keystone Exchange 1099-DA"),
    ]
    vests = [VestRecord("TSL-24", date(2026, 3, 13), D(240), D("92.00")),
             VestRecord("TSL-25", date(2026, 9, 14), D(210), D("101.50"))]
    records = [BasisRecord("BTC 0.04", date(2024, 2, 10), D("2070.00"),
                           "Keystone trade history; 0.04 of 0.16 lot @ 8,280")]
    # Furnace replaced March 2026: capital improvement added to building basis.
    # Prior suspended loss carried from TY2025 Schedule E (Ch9: 2,459).
    duplex = Rental("418 Maple Row, Noblesville IN", date(2019, 6, 1),
                    D("212000.00"),
                    D("26800.00"),
                    {"insurance": D("1680"), "mortgage interest": D("6720"),
                     "repairs": D("940"), "taxes": D("3560"),
                     "utilities": D("1180"), "advertising": D("120")},
                    prior_suspended_loss=D("2459"),
                    # furnace: own 27.5-year schedule from March 2026
                    improvements=[(D("6400.00"), date(2026, 3, 16))])
    return Household(
        "CARTER-2026", FS.MFJ, 45, 44, [corwin, bright, james],
        interest=D("310.00"),
        ordinary_dividends=D("3120.00"), qualified_dividends=D("2680.00"),
        sales=sales, vests=vests, basis_records=records, rentals=[duplex],
        itemized=Itemized(
            mortgage_interest=D("9100.00"),
            real_estate_tax=D("6720.00"),
            state_local_income_tax=D("13120.00"),
            charity_cash=D("13450.00"),   # 1,450 cash + 12,000 DAF
        ),
        dependents=[Dependent("Noah", 18), Dependent("Ava", 15),
                    Dependent("Leo", 10)],
        care_expenses=D("3600.00"), care_qualifying_persons=1,
        # no heat_pump: 25C/25D terminated after 31 Dec 2025
        qualified_529_distribution=D("8500.00"),
        qualified_529_expenses=D("10200.00"),
    )


def run(verbose=True):
    h = household()
    r = compute(h)
    sw = sum((w.state_withholding for w in h.w2s), D(0))
    lw = sum((w.local_withholding for w in h.w2s), D(0))
    st = indiana_it40(r, h, "Hamilton", sw, lw)
    if verbose:
        print("Form 8949")
        for x in r.sch8949:
            print(f"  {x.box} {x.description:<20} proceeds {x.proceeds:>9} "
                  f"basis {x.basis:>9} code {x.code or '-'} "
                  f"adj {x.adjustment:>10} gain {x.gain:>9}")
        for e in r.schE:
            print(f"Schedule E {e.address}: rents {e.rents}, expenses "
                  f"{e.expenses}, dep {e.depreciation}, net {e.net}, "
                  f"allowed {e.allowed}, cf {e.carryforward}")
        for k, v in r.lines.items():
            print(f"  {k:<45} {v:>10}")
        for t in r.trace:
            print("  trace:", t)
        print("Indiana IT-40")
        for k, v in st.lines.items():
            print(f"  {k:<45} {v:>10}")
        for n in st.notes:
            print(" ", n)
    return r, st


if __name__ == "__main__":
    run()
