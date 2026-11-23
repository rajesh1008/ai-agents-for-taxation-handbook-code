"""Transfer pricing: arm's length ranges from comparables, US and Indian methods.

United States (Treas. Reg. 1.482-1(e)(2)(iii)(C)): with comparables of less than perfect
reliability, the arm's length range is the interquartile range. The 25th percentile is the
lowest result such that at least 25% of the results are at or below it; if exactly 25% are
at or below a result, the percentile is the mean of that result and the next higher one.
The same construction gives the 75th percentile and the median (50th). A result outside the
range is adjusted to the median.

India (Income-tax Rules, Rule 10CA, for 6 or more comparables): the range runs from the 35th
to the 65th percentile, each found the same way (lowest value with at least that share of
values at or below it; if the share times n is a whole number, the mean of that value and the
next). A price outside the range is adjusted to the median. With fewer than 6 comparables, the
arithmetic mean applies (with a tolerance band); not modelled here.
"""
from decimal import Decimal
from typing import Dict, List

from ..core.money import D
from ..rules.ty2025 import OutOfScope


def percentile(values: List[Decimal], p: Decimal) -> Decimal:
    v = sorted(values)
    n = len(v)
    pos = D(p) * n                       # p as a fraction, e.g. 0.35
    if pos == pos.to_integral_value():
        k = int(pos)                     # exactly k values at or below the k-th
        return (v[k - 1] + v[k]) / 2
    return v[int(pos.to_integral_value(rounding="ROUND_CEILING")) - 1]


def us_range(values: List[Decimal]) -> Dict[str, Decimal]:
    return {"low": percentile(values, D("0.25")), "median": percentile(values, D("0.5")),
            "high": percentile(values, D("0.75"))}


def india_range(values: List[Decimal]) -> Dict[str, Decimal]:
    if len(values) < 6:
        raise OutOfScope("fewer than 6 comparables: arithmetic mean rule not modelled")
    return {"low": percentile(values, D("0.35")), "median": percentile(values, D("0.5")),
            "high": percentile(values, D("0.65"))}


def adjustment(tested: Decimal, rng: Dict[str, Decimal], base: Decimal,
               tested_is_service_provider: bool = True) -> Dict[str, Decimal]:
    """Adjust a net cost plus margin (PLI = operating profit / operating cost) to the median
    when it falls outside the range. Returns the income adjustment on `base` (operating cost).
    India's s.92(3) bars an adjustment that would reduce income chargeable in India, so for
    an Indian tested party only a shortfall is adjusted (upward)."""
    if rng["low"] <= tested <= rng["high"]:
        return {"in range": True, "adjusted margin": tested, "adjustment": D(0)}
    target = rng["median"]
    adj = (target - tested) * base
    if tested_is_service_provider and adj < 0:
        adj = D(0)           # an excess margin is not reduced by the tested party's country
    return {"in range": False, "adjusted margin": target, "adjustment": adj}
