"""Experiment 4: where in the range should Northbridge India price?

Three policies for the engineering services Northbridge India provides
to the US parent, tax year 2026-27, on Chapter 12's cost base and
comparables (synthetic):
  A  keep cost plus 8.2% and let the adjustment come in assessment
  B  price at the median, 11.2%, with a quarter-four true-up
  C  price at the bottom of the range, 10.4%
For each: extra Indian tax, the US deduction for any extra price paid,
and the group's net cost. A shifted range (the TPO's comparables from
Chapter 30 moving the median up a point) tests C's fragility.
USD/INR 88.0 is illustrative. Michigan tax is left out.
Writes plan_results.json.
"""
from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from levy.core.money import D
from levy.corporate.tp import india_range, adjustment

HERE = Path(__file__).parent
COST = D(420_000_000)                    # Rs 42 crore operating cost
COMPS = [D(x) for x in "6.8 8.9 9.7 10.4 11.2 12.5 13.1 14.6 17.3".split()]
OLD = D("8.2")
INDIA = D("0.25168")
US = D("0.21")
FX = D("88.0")


def policy(margin, rng, priced=True):
    """margin in %; priced=True means the price itself carries it."""
    adj = adjustment(margin / 100, {k: v / 100 for k, v in rng.items()},
                     COST)
    extra_price = (margin - OLD) / 100 * COST if priced else D(0)
    india_extra = (extra_price + adj["adjustment"]) * INDIA
    us_saving = extra_price / FX * US          # USD
    net_rs = india_extra - us_saving * FX
    return {"margin": str(margin), "in_range": adj["in range"],
            "assessment_adjustment_rs": round(adj["adjustment"]),
            "extra_price_rs": round(extra_price),
            "india_extra_tax_rs": round(india_extra),
            "us_tax_saving_usd": round(us_saving),
            "group_net_cost_rs": round(net_rs)}


def main():
    rng = india_range(COMPS)
    shifted = {k: v + D(1) for k, v in rng.items()}
    out = {"range": {k: str(v) for k, v in rng.items()},
           "A": policy(OLD, rng, priced=False),
           "B": policy(rng["median"], rng),
           "C": policy(rng["low"], rng),
           "C_if_range_shifts_1pt": policy(rng["low"], shifted),
           "B_if_range_shifts_1pt": policy(rng["median"], shifted)}
    for k, v in out.items():
        print(k, v)
    (HERE / "plan_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
