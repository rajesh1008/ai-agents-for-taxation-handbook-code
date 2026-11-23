"""ASC 740 income tax provision, simplified: current tax, deferred tax from temporary
differences, and the effective tax rate reconciliation that must tie.

- Current tax: taxes payable for the year under each jurisdiction's law.
- Deferred tax: for each temporary difference between the book (financial statement) carrying
  amount and the tax basis of an asset or liability, a deferred tax asset (DTA) or liability
  (DTL) at the enacted rate expected to apply. Deferred tax expense is the change in the net
  balance (ignoring items through equity and acquisitions, which this module does not model).
- Valuation allowance: a judgment ("more likely than not" that a DTA will not be realised);
  supplied by a person, never computed here.
- Rate reconciliation: statutory rate x pretax income, plus reconciling items, must equal
  total tax expense. Any residual is reported, not hidden.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List, Tuple

from ..core.money import D, ZERO


@dataclass
class TempDiff:
    name: str
    kind: str            # "asset" or "liability"
    book: Decimal        # carrying amount in the financial statements
    tax: Decimal         # tax basis

    def deferred(self, rate: Decimal) -> Decimal:
        """Positive = DTL, negative = DTA."""
        diff = self.book - self.tax
        return (diff if self.kind == "asset" else -diff) * rate


def net_deferred(diffs: List[TempDiff], rate: Decimal) -> Dict[str, Decimal]:
    out = {d.name: d.deferred(rate) for d in diffs}
    out["net DTL (DTA)"] = sum(out.values(), ZERO)
    return out


def deferred_expense(opening: List[TempDiff], closing: List[TempDiff], rate: Decimal,
                     valuation_allowance_change: Decimal = ZERO) -> Decimal:
    return (net_deferred(closing, rate)["net DTL (DTA)"]
            - net_deferred(opening, rate)["net DTL (DTA)"] + valuation_allowance_change)


def rate_reconciliation(pretax: Decimal, statutory: Decimal, items: List[Tuple[str, Decimal]],
                        total_tax_expense: Decimal) -> Dict:
    expected = pretax * statutory
    explained = expected + sum((a for _, a in items), ZERO)
    rows = [("Tax at statutory rate", expected)] + list(items)
    return {
        "rows": [(label, amt, amt / pretax) for label, amt in rows],
        "total": total_tax_expense,
        "effective rate": total_tax_expense / pretax,
        "unexplained": total_tax_expense - explained,
    }


NCTI_RESIDUAL_ETR = D("0.14")   # 12.6% / 90% creditable, before expense allocation


def ncti(*_args, **_kwargs):
    """NCTI (formerly GILTI) and FDDEI depend on expense allocation and basket rules that
    this teaching engine does not model."""
    from ..rules.ty2025 import OutOfScope
    raise OutOfScope("NCTI/FDDEI computation: prepare with a full engine and review")


def cfc_flags(foreign_etr_by_cfc: Dict[str, Decimal]) -> List[str]:
    """Flag CFCs whose foreign ETR is below the rough NCTI no-residual-tax level (14%)."""
    return [f"{name}: foreign ETR {etr * 100:.2f}% below 14%; NCTI may leave US tax"
            for name, etr in foreign_etr_by_cfc.items() if etr < NCTI_RESIDUAL_ETR]
