"""Australia GST on the Business Activity Statement (Simpler BAS labels G1, 1A, 1B).

GST is 10% of the GST-exclusive price (so 1/11 of a GST-inclusive taxable price). Register when
GST turnover reaches A$75,000. Small businesses (GST turnover under A$10 million) report G1
(total sales, GST-inclusive), 1A (GST on sales) and 1B (GST on purchases). Quarterly BAS due
dates: 28 October, 28 February, 28 April and 28 July (lodging through a registered agent can
extend these; not modelled). Amounts are reported in whole dollars without cents. Dated 15 Nov 2026 (IST).
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_DOWN
from typing import Dict, Iterable

from ..core.money import D, ZERO, cents

REGISTRATION = D(75000)
DUE = {1: (10, 28), 2: (2, 28), 3: (4, 28), 4: (7, 28)}   # quarter of FY (Jul-Jun) -> month, day


@dataclass
class Txn:
    kind: str           # "sale" or "purchase"
    amount: Decimal     # GST-inclusive
    taxable: bool = True


def gst_in(amount: Decimal) -> Decimal:
    return cents(amount / 11)


def simpler_bas(txns: Iterable[Txn]) -> Dict[str, Decimal]:
    txns = list(txns)
    g1 = sum((t.amount for t in txns if t.kind == "sale"), ZERO)
    a1 = sum((gst_in(t.amount) for t in txns if t.kind == "sale" and t.taxable), ZERO)
    b1 = sum((gst_in(t.amount) for t in txns if t.kind == "purchase" and t.taxable), ZERO)
    whole = lambda x: x.quantize(D(1), rounding=ROUND_DOWN)     # BAS: whole dollars, no cents
    return {"G1": whole(g1), "1A": whole(a1), "1B": whole(b1),
            "net": whole(a1) - whole(b1), "1A exact": a1, "1B exact": b1}


def due_date(fy_start_year: int, quarter: int) -> date:
    month, day = DUE[quarter]
    year = fy_start_year if quarter == 1 else fy_start_year + 1
    return date(year, month, day)
