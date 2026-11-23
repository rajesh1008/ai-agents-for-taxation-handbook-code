"""UK Class 1 NIC on a multi-week payment: CWG2's three acceptable
exact-percentage methods (2025 to 2026, category A)."""
from decimal import Decimal
from fractions import Fraction

from levy.core.money import D
from .rounding import round_by

WEEK = {"PT": D("242"), "UEL": D("967"), "ST": D("96")}
EE_MAIN, EE_ADD, ER = D("0.08"), D("0.02"), D("0.15")


def _raw(pay, weeks=1):
    pt, uel, st = (WEEK[k] * weeks for k in ("PT", "UEL", "ST"))
    ee = (max(Decimal(0), min(pay, uel) - pt) * EE_MAIN
          + max(Decimal(0), pay - uel) * EE_ADD)
    er = max(Decimal(0), pay - st) * ER
    return ee, er


def method_1(pay, weeks):
    """Multiply the thresholds by the weeks, apply to the total, round."""
    ee, er = _raw(D(pay), weeks)
    return round_by("UK_NIC", ee), round_by("UK_NIC", er)


def _nic_round_exact(x: Fraction) -> Decimal:
    """Nearest penny, exact half-pennies down, on an exact fraction."""
    pence = x * 100
    whole = pence.numerator // pence.denominator
    rest = pence - whole
    return (Decimal(whole + (1 if rest > Fraction(1, 2) else 0)) / 100
            ).quantize(Decimal("0.01"))


def _raw_exact(pay: Fraction, weeks=1):
    f = lambda d: Fraction(str(d))
    pt, uel, st = (f(WEEK[k]) * weeks for k in ("PT", "UEL", "ST"))
    ee = (max(Fraction(0), min(pay, uel) - pt) * f(EE_MAIN)
          + max(Fraction(0), pay - uel) * f(EE_ADD))
    er = max(Fraction(0), pay - st) * f(ER)
    return ee, er


def method_2(pay, weeks, exact=True):
    """Average week, round the weekly figures, multiply by the weeks.
    The average week is a fraction (pay / 3); exact=False uses Decimal
    division, which is not exact either."""
    if exact:
        ee, er = _raw_exact(Fraction(str(D(pay))) / weeks)
        return _nic_round_exact(ee) * weeks, _nic_round_exact(er) * weeks
    ee, er = _raw(D(pay) / weeks)
    return round_by("UK_NIC", ee) * weeks, round_by("UK_NIC", er) * weeks


def method_3(pay, weeks, exact=True):
    """Average week, multiply the weekly figures by the weeks, round."""
    if exact:
        ee, er = _raw_exact(Fraction(str(D(pay))) / weeks)
        return (_nic_round_exact(ee * weeks),
                _nic_round_exact(er * weeks))
    ee, er = _raw(D(pay) / weeks)
    return round_by("UK_NIC", ee * weeks), round_by("UK_NIC", er * weeks)


def compare(pay, weeks=3, exact=True):
    return {"method_1": method_1(pay, weeks),
            "method_2": method_2(pay, weeks, exact),
            "method_3": method_3(pay, weeks, exact)}
