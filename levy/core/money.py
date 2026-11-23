"""Money handling for Levy. Tax arithmetic is done in Decimal, never float."""
from decimal import Decimal, ROUND_HALF_UP, getcontext

getcontext().prec = 28
ZERO = Decimal("0")


def D(x) -> Decimal:
    """Convert int, str or Decimal to Decimal. Floats are refused on purpose."""
    if isinstance(x, float):
        raise TypeError("Use str or int for money, not float: %r" % x)
    return x if isinstance(x, Decimal) else Decimal(str(x))


def whole_dollars(x) -> Decimal:
    """Round to whole dollars, half up (the IRS 'round off to whole dollars' rule)."""
    return D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def cents(x) -> Decimal:
    return D(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
