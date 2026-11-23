"""Rounding rules by form and jurisdiction (Chapter 35).

Each rule is a named function from Decimal to Decimal, with its source.
Python's round() is banker's rounding and float-based; it appears
nowhere in Levy's money paths.
"""
from dataclasses import dataclass
from decimal import (Decimal, ROUND_DOWN, ROUND_HALF_DOWN, ROUND_HALF_UP)
from typing import Callable

from levy.core.money import D


@dataclass(frozen=True)
class Rule:
    code: str
    source: str
    fn: Callable[[Decimal], Decimal]

    def __call__(self, x):
        return self.fn(D(x))


def _q(step, mode):
    return lambda x: x.quantize(Decimal(step), rounding=mode)


def _in_516(x):
    rupees = x.quantize(Decimal("1"), rounding=ROUND_DOWN)
    return (rupees / 10).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * 10


RULES = {r.code: r for r in [
    Rule("US_WHOLE_DOLLAR", "Form 1040 instructions: drop under 50 "
         "cents, 50 to 99 cents up; round only the total",
         _q("1", ROUND_HALF_UP)),
    Rule("US_CENTS", "payroll tax per employee per payment, to the "
         "cent; differences go to Form 941 line 7",
         _q("0.01", ROUND_HALF_UP)),
    Rule("UK_NIC", "CWG2: nearest penny, rounding down exact amounts "
         "of £0.005", _q("0.01", ROUND_HALF_DOWN)),
    Rule("UK_VAT_LINE_DOWN", "Notice 700 17.5.1: line VAT down to the "
         "nearest 0.1p", _q("0.001", ROUND_DOWN)),
    Rule("UK_VAT_LINE_NEAREST", "Notice 700 17.5.1: line VAT to the "
         "nearest 1p", _q("0.01", ROUND_HALF_UP)),
    Rule("UK_VAT_TOTAL_DOWN", "Notice 700 17.5: invoice total VAT "
         "down to a whole penny", _q("0.01", ROUND_DOWN)),
    Rule("IN_516", "Income-tax Act 2025 s.516: ignore paise, then "
         "nearest Rs 10, a last figure of 5 or more up", _in_516),
]}


def round_by(code, x):
    return RULES[code](x)


def total_then_round(amounts, code="US_WHOLE_DOLLAR"):
    """The 1040 rule: add with cents, round only the total."""
    return round_by(code, sum((D(a) for a in amounts), Decimal(0)))


def round_then_total(amounts, code="US_WHOLE_DOLLAR"):
    """What the instructions forbid: round each, then add."""
    return sum((round_by(code, a) for a in amounts), Decimal(0))
