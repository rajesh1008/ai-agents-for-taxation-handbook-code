"""Lakeview Bakery LLC (Carmel, Indiana): the February 2027 ST-103.

The taxability master holds one approved decision per SKU, made by
levy.indirect.taxability from facts a person confirmed. February's
point-of-sale export gives sales by SKU and channel. Synthetic data.
Run from code/:  python -m chapters.ch27_indirect_agents.lakeview_feb
"""
from levy.core.money import D, ZERO
from levy.indirect.st103 import ST103, due_date
from levy.indirect.taxability import decide_in, facts_from_dict
from chapters.ch27_indirect_agents.oracle_facts import BASE

BAKERY = dict(bakery_item=True, sweetened=True, mixed_by_seller=True)
SKUS = {   # sku: (description, facts differing from BASE)
    "BRD-SD": ("Sourdough loaf", dict(bakery_item=True,
                                      mixed_by_seller=True)),
    "CRS-6": ("Croissants, box of six", BAKERY),
    "CIN-W": ("Cinnamon roll, warm from the oven, bagged",
              dict(BAKERY, heated_by_seller=True)),
    "CAK-W": ("Whole layer cake, boxed", BAKERY),
    "CAK-SL": ("Cake slice, plated with a fork",
               dict(BAKERY, utensils_by_seller=True)),
    "COF-H": ("Latte or coffee, hot, in a cup",
              dict(liquid_beverage=True, heated_by_seller=True,
                   milk_or_substitute=True, utensils_by_seller=True)),
    "SND-T": ("Turkey sandwich, made to order",
              dict(mixed_by_seller=True)),
    "TEA-B": ("Sweetened iced tea, bottled",
              dict(liquid_beverage=True, sweetened=True)),
    "WTR-B": ("Bottled spring water", dict(liquid_beverage=True)),
    "OJ-B": ("Orange juice, 100%, bottled",
             dict(liquid_beverage=True, juice_over_50pct=True,
                  requires_refrigeration=True)),
    "MUG": ("Lakeview mug", dict(ingested_by_humans=False)),
}
FEB_2027 = {   # sku: (counter, Shopify shipped to IN, wholesale)
    "BRD-SD": (D("9840.00"), D("1210.00"), D("7920.00")),
    "CRS-6": (D("11380.00"), D("0"), D("2140.00")),
    "CIN-W": (D("6215.00"), D("0"), D("0")),
    "CAK-W": (D("8460.00"), D("2950.00"), D("0")),
    "CAK-SL": (D("4190.00"), D("0"), D("0")),
    "COF-H": (D("17325.50"), D("0"), D("0")),
    "SND-T": (D("8804.00"), D("0"), D("0")),
    "TEA-B": (D("1162.00"), D("0"), D("0")),
    "WTR-B": (D("736.00"), D("0"), D("0")),
    "OJ-B": (D("1098.00"), D("0"), D("0")),
    "MUG": (D("468.00"), D("372.00"), D("0")),
}
SHOPIFY_OUT_OF_STATE = D("2264.00")   # shipped to Ohio: no nexus
MARKETPLACE = D("3870.00")            # delivery apps collect the tax
USE_TAX_BASE = D("1150.00")   # display case bought online, no tax
PRIOR_FY_LIABILITY = D("31406.17")    # state FY to 30 June 2026


# SIB 29 Appendix B: prepared food sales / total food sales. The
# numerator counts non-bakery food sold heated or mixed by the seller
# or needing a plate, cup or glass, and bakery items needing a plate;
# warm bakery items are not counted. 75% or more makes the seller a
# "restaurant", and then ready-to-eat items are taxable.
PREPARED_SKUS = {"COF-H", "SND-T", "CAK-SL"}


def prepared_food_pct():
    food = {s: sum(a, ZERO) for s, a in FEB_2027.items() if s != "MUG"}
    num = sum(v for s, v in food.items() if s in PREPARED_SKUS)
    den = sum(food.values()) + SHOPIFY_OUT_OF_STATE + MARKETPLACE
    return num, den, (num / den * 100).quantize(D("0.1"))


def taxability_master():
    return {sku: decide_in(facts_from_dict(dict(BASE, **f)))
            for sku, (_, f) in SKUS.items()}


def run(verbose=True):
    master = taxability_master()
    total = exempt = ZERO
    for sku, amounts in FEB_2027.items():
        amt = sum(amounts, ZERO)
        total += amt
        if master[sku].status == "EXEMPT":
            exempt += amt
        assert master[sku].status != "REVIEW", sku
    total += SHOPIFY_OUT_OF_STATE + MARKETPLACE
    exempt += SHOPIFY_OUT_OF_STATE        # out-of-state: deduction
    r = ST103(total, exempt, MARKETPLACE, USE_TAX_BASE,
              PRIOR_FY_LIABILITY)
    lines = r.lines()
    lines["10"] = lines["5"] + lines["7"] - lines["6"]   # EFT
    lines["11"] = ZERO
    due = due_date(2027, 2, PRIOR_FY_LIABILITY)
    if verbose:
        for sku, t in master.items():
            print(f"  {sku:<7}{SKUS[sku][0]:<42}{t.status:<8}"
                  f"{t.cite}")
        for k, v in lines.items():
            print(f"  line {k:>2}  {v:>12,}")
        print("  due", due.isoformat(), due.strftime("%A"))
        n, d_, pct = prepared_food_pct()
        print(f"  prepared food {n:,} of food {d_:,} = {pct}% "
              "(restaurant at 75%)")
    return master, lines, due


if __name__ == "__main__":
    run()
