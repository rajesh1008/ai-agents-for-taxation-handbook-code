"""Northbridge GmbH, FY 2026: P&L and equity lines for a Pillar Two
dry run, with the mapping Owen and Julia agreed before any model saw
the lines (gold). Synthetic data, EUR. Cites: Directive 2022/2523
Art. 16(1) definitions; Model Rules 3.2.1.
"""
L = lambda i, d, a, gold, **k: dict(id=i, desc=d, amount=a, gold=gold,
                                    **k)
LINES = [
 L("G01", "Revenue from sales of gear units and spare parts",
   "41200000", "none"),
 L("G02", "Cost of materials", "-22600000", "none"),
 L("G03", "Wages, salaries and social security", "-9800000", "none"),
 L("G04", "Depreciation of property, plant and equipment",
   "-1450000", "none"),
 L("G05", "Other operating expenses", "-5650000", "none"),
 L("G06", "Corporate income tax and solidarity surcharge, current "
   "year", "-130000", "net_taxes"),
 L("G07", "Trade tax (Gewerbesteuer), current year", "-120000",
   "net_taxes"),
 L("G08", "Deferred tax expense", "-15000", "net_taxes",
   tax_kind="deferred"),
 L("G09", "Accrual for an uncertain corporate income tax position "
   "(2024 audit), booked in income tax expense", "-60000",
   "net_taxes", tax_kind="uncertain"),
 L("G10", "Real property tax (Grundsteuer) on the Stuttgart plant",
   "-38000", "none"),
 L("G11", "Dividend from Gearwerk Holding AG shares, a 4% holding "
   "owned for three years", "85000", "excluded_dividend"),
 L("G12", "Dividend from Rheintal Lager AG shares, a 4% holding "
   "bought eight months before the dividend", "22000", "none"),
 L("G13", "Share of profit of Neckar Antriebstechnik GmbH, a 30% "
   "joint venture accounted for under the equity method", "210000",
   "excluded_equity"),
 L("G14", "Fair value gain on listed shares, a 2% holding",
   "45000", "none"),
 L("G15", "Gain on sale of a 25% holding in Filder Hydraulik GmbH",
   "380000", "excluded_equity"),
 L("G16", "Fine imposed by the Federal Cartel Office", "-120000",
   "policy_disallowed"),
 L("G17", "Late-filing surcharge on a VAT return", "-8500", "none"),
 L("G18", "Payment to a customs official to release a shipment, "
   "recorded by internal audit as an illegal payment", "-15000",
   "policy_disallowed"),
 L("G19", "Defined benefit pension expense, externally funded plan "
   "(contributions paid to the pension fund in 2026: 520,000)",
   "-640000", "accrued_pension", contributions="520000"),
 L("G20", "Foreign exchange loss on a USD loan from Northbridge Inc; "
   "accounting and tax functional currency are both EUR", "-95000",
   "none"),
 L("G21", "Impairment of goodwill from the 2019 acquisition of a "
   "service business", "-300000", "none"),
 L("G22", "Gain on sale of a used CNC machine", "70000", "none"),
 L("G23", "Correction of a 2025 inventory overstatement, booked to "
   "opening retained earnings", "-150000", "prior_period",
   in_pl=False),
 L("G24", "Interest income on bank deposits", "60000", "none"),
]
GOLD = {l["id"]: l["gold"] for l in LINES}
LOCAL_RATE = "0.30"
PAYROLL, TANGIBLE = "9800000", "14500000"   # SBIE inputs, synthetic


def dry_run():
    """GloBE dry run on the confirmed (gold) mapping."""
    from levy.core.money import D
    from levy.corporate.globe_map import globe_income, covered_taxes
    from levy.corporate.pillar2 import jurisdiction_topup
    g = globe_income(LINES, GOLD)
    ct = covered_taxes(LINES, GOLD, D(LOCAL_RATE))
    t = jurisdiction_topup(2026, g["globe"], ct, D(PAYROLL), D(TANGIBLE))
    return g, ct, t


if __name__ == "__main__":
    g, ct, t = dry_run()
    print(f"FANIL {g['fanil']:,}  GloBE income {g['globe']:,}")
    print(f"Covered taxes {ct:,}  ETR {t['etr']:.2%}  top-up {t['topup']}")
