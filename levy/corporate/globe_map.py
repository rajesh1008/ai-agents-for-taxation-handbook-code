"""Pillar Two: map a constituent entity's P&L and equity lines to the
GloBE adjustments, then compute GloBE income and adjusted covered taxes
for one jurisdiction (simplified).

Categories follow Article 3.2.1 of the OECD GloBE Model Rules and
Article 16(2) of Council Directive (EU) 2022/2523 (definitions in its
Article 16(1); text saved in chapters/ch28_corporate_agents/sources/).
Simplifications, stated in Chapter 28: deferred tax is recast at 15%
when the expected rate is higher (Model Rules 4.4.1) with no recapture;
an accrued uncertain tax position is excluded from covered taxes; no
elections. The mapping of each line is a person's decision; this
module only applies it.
"""
from decimal import Decimal
from typing import Dict, List

from ..core.money import D, ZERO

CATEGORIES = {
    "net_taxes": "Net taxes expense (covered taxes, current or "
                 "deferred, in the accounts)",
    "excluded_dividend": "Excluded dividend",
    "excluded_equity": "Excluded equity gain or loss",
    "revaluation": "Included revaluation method gain or loss",
    "art63_disposal": "Gain or loss on assets and liabilities "
                      "excluded under Article 6.3 (reorganisations)",
    "asymmetric_fx": "Asymmetric foreign currency gain or loss",
    "policy_disallowed": "Policy disallowed expense",
    "prior_period": "Prior period error or change in accounting "
                    "principle",
    "accrued_pension": "Accrued pension expense",
    "none": "No GloBE adjustment",
}
MIN_RATE = D("0.15")


def globe_income(lines: List[Dict], mapping: Dict[str, str]) -> Dict:
    """lines: id, amount (income +, expense -), in_pl (False for an
    opening-equity change), optional 'contributions' for pensions."""
    fanil = sum(D(l["amount"]) for l in lines if l.get("in_pl", True))
    adj = ZERO
    for l in lines:
        cat, a = mapping[l["id"]], D(l["amount"])
        if cat == "none":
            if not l.get("in_pl", True):
                continue
        elif cat in ("net_taxes", "policy_disallowed"):
            adj -= a                      # add the expense back
        elif cat in ("excluded_dividend", "excluded_equity",
                     "art63_disposal", "revaluation", "asymmetric_fx"):
            adj -= a                      # take the item out
        elif cat == "accrued_pension":
            adj += -a - D(l["contributions"])   # expense - paid
        elif cat == "prior_period":
            adj += a                      # opening-equity change in
    return {"fanil": fanil, "adjustments": adj, "globe": fanil + adj}


def covered_taxes(lines: List[Dict], mapping: Dict[str, str],
                  local_rate: Decimal) -> Decimal:
    tot = ZERO
    for l in lines:
        if mapping[l["id"]] != "net_taxes":
            continue
        a = -D(l["amount"])
        kind = l.get("tax_kind", "current")
        if kind == "deferred" and local_rate > MIN_RATE:
            a = a * MIN_RATE / local_rate
        if kind == "uncertain":
            continue
        tot += a
    return tot
