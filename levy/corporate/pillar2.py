"""Pillar Two (GloBE) for one jurisdiction, simplified, plus the transitional safe harbour tests.

- Applies to groups with consolidated revenue of at least EUR 750 million in two of the four
  preceding fiscal years.
- Jurisdictional ETR = adjusted covered taxes / net GloBE income (all constituent entities in
  the jurisdiction blended).
- Top-up tax percentage = 15% - ETR (if positive).
- Excess profit = net GloBE income - substance-based income exclusion (SBIE).
- SBIE = payroll rate x eligible payroll costs + tangible rate x carrying value of eligible
  tangible assets; transition rates decline each year to 5%/5% from 2033.
- Top-up tax = top-up % x excess profit + additional current top-up - QDMTT payable.
- Transitional CbCR safe harbour (fiscal years beginning on or before 31 Dec 2026 and ending
  before 1 July 2028): de minimis (CbCR revenue < EUR 10m and profit < EUR 1m), simplified ETR
  (15% / 16% / 17% for 2023-24 / 2025 / 2026), or routine profits (profit <= SBIE).
"""
from decimal import Decimal
from typing import Dict

from ..core.money import D, ZERO

MIN_RATE = D("0.15")
THRESHOLD_EUR = D(750_000_000)

# (payroll, tangible) SBIE transition rates by fiscal year starting in that calendar year
SBIE_RATES = {2023: (D("0.100"), D("0.080")), 2024: (D("0.098"), D("0.078")),
              2025: (D("0.096"), D("0.076")), 2026: (D("0.094"), D("0.074")),
              2027: (D("0.092"), D("0.072")), 2028: (D("0.090"), D("0.070"))}

SIMPLIFIED_ETR = {2023: D("0.15"), 2024: D("0.15"), 2025: D("0.16"), 2026: D("0.17")}


def in_scope(revenues_eur_last4) -> bool:
    return sum(1 for r in revenues_eur_last4 if D(r) >= THRESHOLD_EUR) >= 2


def sbie(year: int, payroll: Decimal, tangible: Decimal) -> Decimal:
    p, t = SBIE_RATES[year]
    return payroll * p + tangible * t


def jurisdiction_topup(year: int, globe_income: Decimal, covered_taxes: Decimal,
                       payroll: Decimal, tangible: Decimal,
                       qdmtt: Decimal = ZERO) -> Dict[str, Decimal]:
    if globe_income <= 0:
        return {"etr": None, "topup_pct": ZERO, "sbie": ZERO, "excess": ZERO,
                "topup": ZERO, "note": "net GloBE loss: no top-up (loss rules apply)"}
    etr = covered_taxes / globe_income
    pct = max(MIN_RATE - etr, ZERO)
    s = sbie(year, payroll, tangible)
    excess = max(globe_income - s, ZERO)
    gross = pct * excess
    return {"etr": etr, "topup_pct": pct, "sbie": s, "excess": excess,
            "gross_topup": gross, "qdmtt": qdmtt, "topup": max(gross - qdmtt, ZERO)}


def transitional_safe_harbour(year: int, cbcr_revenue_eur: Decimal,
                              cbcr_profit_eur: Decimal, simplified_taxes_eur: Decimal,
                              sbie_eur: Decimal) -> Dict:
    tests = {}
    tests["de minimis"] = cbcr_revenue_eur < D(10_000_000) and cbcr_profit_eur < D(1_000_000)
    if cbcr_profit_eur > 0:
        tests["simplified ETR"] = (simplified_taxes_eur / cbcr_profit_eur
                                   >= SIMPLIFIED_ETR[year])
    else:
        tests["simplified ETR"] = False
    tests["routine profits"] = cbcr_profit_eur <= sbie_eur
    return {"tests": tests, "passes": any(tests.values())}
