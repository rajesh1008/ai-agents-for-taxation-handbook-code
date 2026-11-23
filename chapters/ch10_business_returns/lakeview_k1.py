"""Lakeview Bakery Inc (S corporation), 2025: Schedule K to Maya's K-1, her stock basis and her 1040.

Synthetic. Schedule K from Chapter 6 after the section 179 correction. Maya Torres owns all 100
shares. Opening stock basis is from Ashgrove's basis worksheet ($48,000 at 1 January 2025).
Also: what per-share-per-day allocation would have done if Maya had sold 20 shares to her
brother on 1 October 2025 (a what-if; she did not).

Run from code/:  python -m chapters.ch10_business_returns.lakeview_k1
"""
from datetime import date

from levy.core.money import D, ZERO, whole_dollars
from levy.core.models import FilingStatus as FS
from levy.entities import qbi
from levy.entities.k1 import Holding, per_share_per_day, s_corp_stock_basis
from levy.rules.ty2025 import regular_tax, STANDARD_DEDUCTION

SCHEDULE_K = {"1 ordinary": D(72557), "4 interest": D(312), "11 sec 179": D(38900),
              "12a charity": D(2500), "16c nondeductible": D(1350), "16d distributions": D(37720)}
OPENING_BASIS = D(48000)
MAYA_W2_BOX1 = D(69840)       # $72,000 salary less 3% 401(k) deferral


def maya_1040():
    k = SCHEDULE_K
    # Schedule E Part II, nonpassive: ordinary income less the section 179 deduction
    # (179 is limited to taxable business income: wages + business income, comfortably above)
    sch_e = k["1 ordinary"] - k["11 sec 179"]
    agi = MAYA_W2_BOX1 + k["4 interest"] + sch_e
    before_qbi = agi - STANDARD_DEDUCTION[FS.SINGLE]       # charity only helps if itemizing
    q = qbi.deduction(sch_e, before_qbi, joint=False)       # QBI: ordinary less 179
    ti = before_qbi - q
    return {"wages": MAYA_W2_BOX1, "interest": k["4 interest"], "Sch E nonpassive": sch_e,
            "AGI": agi, "standard deduction": STANDARD_DEDUCTION[FS.SINGLE],
            "QBI deduction": q, "taxable income": ti, "tax": regular_tax(ti, FS.SINGLE)}


def run(verbose=True):
    basis = s_corp_stock_basis(OPENING_BASIS, SCHEDULE_K)
    m = maya_1040()
    what_if = per_share_per_day(SCHEDULE_K, [Holding("Maya", 100, date(2025, 1, 1), date(2025, 9, 30)),
                                             Holding("Maya", 80, date(2025, 10, 1), date(2025, 12, 31)),
                                             Holding("Marco Torres", 20, date(2025, 10, 1),
                                                     date(2025, 12, 31))])
    if verbose:
        print("Maya's K-1 (100 of 100 shares):", {k: f"{v:,}" for k, v in SCHEDULE_K.items()})
        print("Stock basis (Reg. 1.1367-1(f) order):")
        for s, v in basis.steps:
            print(f"  {s:<28}{v:>10,}")
        print(f"  {'closing':<28}{basis.closing:>10,}   gain on distribution {basis.gain_on_distribution}"
              f"   suspended {basis.suspended_losses}")
        print("Maya's 1040 (federal, simplified):")
        for k, v in m.items():
            print(f"  {k:<24}{v:>10,}")
        print("What if 20 shares had been sold on 1 Oct (per share, per day):")
        for o, items in what_if.items():
            print(f"  {o:<14}", {k: f"{v:,}" for k, v in items.items()})
    return basis, m, what_if


if __name__ == "__main__":
    run()
