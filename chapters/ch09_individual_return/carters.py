"""The Carters' corrected 2025 return (synthetic), as Rebecca prepared it in June 2026.

Run from code/:  python -m chapters.ch09_individual_return.carters
"""
from datetime import date

from levy.core.money import D
from levy.core.models import FilingStatus as FS, Dependent
from levy.individual.facts import (Household, W2Full, Lot1099B, VestRecord, BasisRecord,
                                   Rental, Itemized)
from levy.individual.return1040 import compute

FED_EMILY, FED_JAMES = D("17950.00"), D("26811.40")   # W-2 box 2


def household(fed_emily=FED_EMILY, fed_james=FED_JAMES, heat_pump_qmid="QM-7K2P9X") -> Household:
    emily = W2Full("Corwin Pharmaceuticals Inc", "spouse", D("118600.00"), fed_emily,
                   D("127000.00"), D("1841.50"), D("3558.00"), D("1304.60"))
    james = W2Full("Tessellate Software Inc", "primary", D("182910.00"), fed_james,
                   D("206410.00"), D("3050.64"), D("5487.30"), D("2012.01"),
                   box14={"RSU": D("38410.00")})
    sales = [
        # sell-to-cover at each vest, then the remainder in November; basis reported as 0
        Lot1099B("RSU TSL-22 66 sh", date(2025, 3, 14), date(2025, 3, 14), D("5775.00"), D("0"),
                 source="Fidelis Brokerage 1099-B"),
        Lot1099B("RSU TSL-22 154 sh", date(2025, 3, 14), date(2025, 11, 18), D("15246.00"), D("0"),
                 source="Fidelis Brokerage 1099-B"),
        Lot1099B("RSU TSL-23 60 sh", date(2025, 9, 15), date(2025, 9, 15), D("5748.00"), D("0"),
                 source="Fidelis Brokerage 1099-B"),
        Lot1099B("RSU TSL-23 140 sh", date(2025, 9, 15), date(2025, 11, 18), D("13860.00"), D("0"),
                 source="Fidelis Brokerage 1099-B"),
        Lot1099B("BTC 0.12", date(2024, 2, 10), date(2025, 3, 14), D("9840.00"), None,
                 form="1099-DA", source="Keystone Exchange 1099-DA"),
        Lot1099B("BTC 0.05", date(2024, 6, 3), date(2025, 12, 31), D("4705.00"), None,
                 form="1099-DA", source="Keystone Exchange 1099-DA"),
    ]
    vests = [VestRecord("TSL-22", date(2025, 3, 14), D(220), D("87.50")),
             VestRecord("TSL-23", date(2025, 9, 15), D(200), D("95.80"))]
    records = [BasisRecord("BTC 0.12", date(2024, 2, 10), D("6210.00"),
                           "Keystone Exchange trade history CSV, buy 10 Feb 2024"),
               BasisRecord("BTC 0.05", date(2024, 6, 3), D("3445.00"),
                           "Keystone Exchange trade history CSV, buy 3 Jun 2024")]
    duplex = Rental("418 Maple Row, Noblesville IN", date(2019, 6, 1), D("212000.00"),
                    D("25900.00"),
                    {"insurance": D("1610"), "mortgage interest": D("6980"), "repairs": D("2860"),
                     "taxes": D("3420"), "utilities": D("1240"), "advertising": D("160")},
                    prior_suspended_loss=D("4380"))
    return Household(
        "CARTER-2025", FS.MFJ, 44, 43, [emily, james],
        interest=D("1240.00"), ordinary_dividends=D("2860.00"), qualified_dividends=D("2410.00"),
        sales=sales, vests=vests, basis_records=records, rentals=[duplex],
        itemized=Itemized(mortgage_interest=D("8950.00"), real_estate_tax=D("6480.00"),
                          state_local_income_tax=D("12361.91"), charity_cash=D("1450.00")),
        dependents=[Dependent("Noah", 17), Dependent("Ava", 14), Dependent("Leo", 9)],
        care_expenses=D("3400.00"), care_qualifying_persons=1,
        heat_pump_cost=D("11200.00"), heat_pump_qmid=heat_pump_qmid,
        qualified_529_distribution=D("8000.00"), qualified_529_expenses=D("9600.00"))


def run(verbose=True):
    r = compute(household())
    if verbose:
        print("Form 8949")
        for x in r.sch8949:
            print(f"  {x.box} {x.description:<20} proceeds {x.proceeds:>9} basis {x.basis:>9} "
                  f"code {x.code or '-'} adj {x.adjustment:>10} gain {x.gain:>9}  [{x.evidence}]")
        for e in r.schE:
            print(f"Schedule E {e.address}: rents {e.rents}, expenses {e.expenses}, depreciation "
                  f"{e.depreciation}, net {e.net}, allowed {e.allowed}, carryforward {e.carryforward}")
        for k, v in r.lines.items():
            print(f"  {k:<45} {v:>10}")
        for t in r.trace:
            print("  trace:", t)
    return r


if __name__ == "__main__":
    run()
