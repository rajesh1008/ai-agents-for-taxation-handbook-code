"""Experiment 1: where money arithmetic goes wrong without a model.

(a) Social Security tax at 6.2% on every cent amount up to $20,000:
    float with round(), float with half-up, and Decimal half-up.
(b) Floats through JSON: 10,000 pay lines summed as floats and as
    Decimal.
(c) Form 1040 rounding order: round each amount, or add with cents
    and round the total, for 100,000 random five-item lines.
(d) UK NIC on three-week payments: CWG2's three methods, every penny
    from £300.00 to £9,000.00.
(e) UK VAT on 10,000 random invoices: Notice 700's three methods.
(f) India s.516 against Python's round(x, -1).

    python -m chapters.ch35_arithmetic.money_exp
"""
import json
import math
import random
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from levy.arith.nic import compare
from levy.arith.rounding import (round_by, round_then_total,
                                 total_then_round)
from levy.arith.vat import invoice_vat

HERE = Path(__file__).resolve().parent
C = Decimal("0.01")


def fica_floats(max_cents=2_000_000):
    rate_f, rate_d = 0.062, Decimal("0.062")
    diff_round = diff_halfup = 0
    first = None
    for c in range(1, max_cents + 1):
        exact = (Decimal(c) / 100 * rate_d).quantize(C, ROUND_HALF_UP)
        f = c / 100 * rate_f
        r1 = Decimal(str(round(f, 2)))
        r2 = Decimal(str(math.floor(f * 100 + 0.5) / 100))
        if r1 != exact:
            diff_round += 1
            first = first or (c / 100, str(r1), str(exact))
        diff_halfup += r2 != exact
    return {"amounts": max_cents, "float_round_differs": diff_round,
            "float_halfup_differs": diff_halfup, "first": first}


def json_sum(n=10_000, seed=35):
    rng = random.Random(seed)
    lines = [f"{rng.randint(1, 500_000) / 100:.2f}" for _ in range(n)]
    doc = json.dumps({"lines": [float(x) for x in lines]})
    as_float = sum(json.loads(doc)["lines"])
    as_dec = sum(Decimal(x) for x in lines)
    as_dec_json = sum(json.loads(doc, parse_float=Decimal)["lines"])
    return {"n": n, "float_sum": repr(as_float), "decimal_sum": str(as_dec),
            "float_sum_cents_off": str((Decimal(repr(as_float)) - as_dec)
                                       .quantize(Decimal("0.000001"))),
            "parse_float_decimal_equal": as_dec_json == as_dec}


def rounding_order(n=100_000, seed=35):
    rng = random.Random(seed)
    differ, worst = 0, Decimal(0)
    for _ in range(n):
        items = [Decimal(rng.randint(1, 1_000_000)) / 100 for _ in range(5)]
        a, b = total_then_round(items), round_then_total(items)
        if a != b:
            differ += 1
            worst = max(worst, abs(a - b))
    return {"lines": n, "differ": differ, "worst": str(worst)}


def nic_methods(lo=30_000, hi=900_000):
    differ, worst, example, dec_wrong, dec_ex = 0, Decimal(0), None, 0, None
    for p in range(lo, hi + 1):
        pay = Decimal(p) / 100
        r = compare(pay, 3)
        rd = compare(pay, 3, exact=False)
        if rd != r:
            dec_wrong += 1
            dec_ex = dec_ex or (str(pay), {k: [str(x) for x in v]
                                           for k, v in rd.items()},
                                {k: [str(x) for x in v]
                                 for k, v in r.items()})
        vals = {k: v[0] + v[1] for k, v in r.items()}
        spread = max(vals.values()) - min(vals.values())
        if spread:
            differ += 1
            if spread > worst:
                worst, example = spread, (str(pay), {k: [str(x) for x in v]
                                                     for k, v in r.items()})
    return {"payments": hi - lo + 1, "differ": differ, "worst": str(worst),
            "example": example, "decimal_division_wrong": dec_wrong,
            "decimal_example": dec_ex}


def vat_methods(n=10_000, seed=35, rate="0.20"):
    rng = random.Random(seed)
    rate = Decimal(rate)
    out = {"invoices": n, "line_down_vs_total": 0, "nearest_vs_total": 0,
           "max_nearest_minus_total": "0"}
    worst = Decimal(0)
    for _ in range(n):
        lines = [Decimal(rng.randint(1, 50_000)) / 100
                 for _ in range(rng.randint(5, 20))]
        t = invoice_vat(lines, rate, method="total")
        d = invoice_vat(lines, rate, method="line_down")
        e = invoice_vat(lines, rate, method="line_nearest")
        out["line_down_vs_total"] += d != t
        out["nearest_vs_total"] += e != t
        worst = max(worst, abs(e - t))
    out["max_nearest_minus_total"] = str(worst)
    return out


def india_516(lo=250_000, hi=260_000):
    differ, ex = 0, None
    for x in range(lo, hi):
        a = round_by("IN_516", x)
        b = round(x, -1)
        if a != b:
            differ += 1
            ex = ex or (x, str(a), b)
    return {"incomes": hi - lo, "python_round_differs": differ,
            "first": ex}


def run():
    out = {"fica": fica_floats(), "json": json_sum(),
           "order": rounding_order(), "nic": nic_methods(),
           "vat": vat_methods(), "vat_5": vat_methods(rate="0.05"), "india": india_516()}
    (HERE / "money_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
