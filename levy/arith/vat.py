"""UK VAT on an invoice, by the Notice 700 methods (Chapter 35)."""
from decimal import Decimal

from levy.core.money import D
from .rounding import round_by


def invoice_vat(lines, rate=D("0.20"), method="total"):
    """lines: net amounts in pounds. Methods:
    total        VAT on the invoice total, rounded down to a penny
    line_down    each line down to 0.1p, total rounded down to a penny
    line_nearest each line to the nearest penny, then summed"""
    nets = [D(x) for x in lines]
    if method == "total":
        return round_by("UK_VAT_TOTAL_DOWN", sum(nets, Decimal(0)) * rate)
    if method == "line_down":
        s = sum((round_by("UK_VAT_LINE_DOWN", n * rate) for n in nets),
                Decimal(0))
        return round_by("UK_VAT_TOTAL_DOWN", s)
    if method == "line_nearest":
        return sum((round_by("UK_VAT_LINE_NEAREST", n * rate)
                    for n in nets), Decimal(0))
    raise ValueError(method)
