"""Northbridge GmbH (Stuttgart) supplies under EU VAT, and the UK branch's nine-box return.

Synthetic data. Run from code/:  python -m chapters.ch11_indirect_tax.northbridge_vat
"""
from levy.core.money import D, cents
from levy.indirect.vat import Supply, UKLine, eu_treatment, uk_nine_box
from levy.rules.ty2025 import OutOfScope

GMBH = [
    ("Gearboxes to a Stuttgart machine builder", Supply("goods", "DE", "DE", True, True)),
    ("Gearboxes to a Lyon integrator, FR VAT number valid",
     Supply("goods", "DE", "FR", True, True)),
    ("Spares to a Polish workshop, VAT number fails VIES",
     Supply("goods", "DE", "PL", True, False)),
    ("Commissioning engineers for a Dutch plant (B2B service)",
     Supply("services", "DE", "NL", True, True)),
    ("Condition-monitoring app subscriptions to Austrian hobbyists (TBE, B2C), "
     "EU cross-border B2C sales EUR 64,000 this year",
     Supply("services", "DE", "AT", False, tbe=True, eu_b2c_cross_border_ytd=D(64000))),
    ("Gearboxes exported to a Basel customer", Supply("goods", "DE", "NON-EU", True)),
    ("Admission to a training seminar held in Paris",
     Supply("services", "DE", "FR", False, special="admission to an event (Art. 53/54)")),
]

UK_Q3_2026 = [   # Leeds branch, quarter ended 30 September 2026 (GBP)
    UKLine("sale", D(1240000), D(248000)),        # standard-rated UK sales
    UKLine("sale", D(180000), D(0)),              # zero-rated exports
    UKLine("purchase", D(610000), D(112400)),     # UK purchases (some zero-rated or exempt)
    UKLine("purchase", D(170000), D(34000)),      # imports, postponed VAT accounting
]


def run(verbose=True):
    out = []
    for desc, s in GMBH:
        try:
            t = eu_treatment(s)
            out.append((desc, t))
            if verbose:
                rate = f"{t.rate * 100:.0f}%"
                print(f"  {desc}\n      -> {t.taxed_in}: {t.mechanism} ({rate}) {t.note}")
        except OutOfScope as e:
            out.append((desc, None))
            if verbose:
                print(f"  {desc}\n      -> REFUSED: {e}")
    boxes = uk_nine_box(UK_Q3_2026)
    if verbose:
        print("\nUK branch VAT return, quarter to 30 Sep 2026 (due 7 Nov 2026):")
        for k in ("1", "2", "3", "4", "5", "6", "7", "8", "9"):
            print(f"  Box {k}: {boxes[k]:>12,}")
        print(f"  ({boxes['direction']})")
    return out, boxes


if __name__ == "__main__":
    run()
