"""German VAT pre-return (USt 1 A) and recapitulative statement (ZM)
lines from validated EN 16931 invoices: the sales side only.

Sources (code/chapters/ch27_indirect_agents/sources/, 16 Nov 2026):
- BMF letter of 29 Dec 2025 with the 2026 form models: line 13 Kz 81
  (19% supplies; base in whole euros without cents, tax in euros and
  cents), line 19 Kz 41 (intra-Community supplies to customers with a
  VAT number), line 35 Kz 21 (services with place of supply in another
  member state, s.18b sentence 1 no. 2 UStG). Due on the 10th day
  after the period. The 2027 models were not yet published.
- s.18a UStG: ZM by the 25th day after the month for goods (quarterly
  if goods stay at or below EUR 50,000 a quarter); s.3a(2) services
  quarterly, in the last month's ZM for a monthly filer. Codes L, S.
- A deadline on a weekend moves to the next working day (s.108(3) AO).
  Public holidays are not modelled.
Input VAT (Kz 66) comes from the purchase ledger and is not modelled
here. An invoice that fails einvoice.validate is refused.
"""
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_DOWN
from typing import Dict, Iterable, List, Set

from ..core.money import D, ZERO
from . import einvoice


class NotReturnable(Exception):
    pass


@dataclass
class ZMRow:
    vat_id: str
    kind: str          # "L" goods, "S" services under s.3a(2)
    base: Decimal


def _next_working_day(d: date) -> date:
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def ustva_due(year: int, month: int) -> date:
    ny, nm = (year + 1, 1) if month == 12 else (year, month + 1)
    return _next_working_day(date(ny, nm, 10))


def zm_due(year: int, month: int) -> date:
    ny, nm = (year + 1, 1) if month == 12 else (year, month + 1)
    return _next_working_day(date(ny, nm, 25))


def sales_lines(invoices: Iterable[dict], services: Set[str]
                ) -> Dict[str, object]:
    """services: invoice numbers (BT-1) that are B2B services under
    s.3a(2). An AE breakdown on any other invoice is a domestic
    reverse charge (s.13b) or goods, which this module does not
    model."""
    kz81_base = kz81_tax = kz41 = kz21 = ZERO
    zm: Dict[tuple, Decimal] = {}
    for inv in invoices:
        bad = einvoice.validate(inv)
        if bad:
            raise NotReturnable(f"{inv['BT-1']}: {bad}")
        for b in inv["BG-23"]:
            cat, base = b["BT-118"], D(b["BT-116"])
            if cat == "S" and D(b["BT-119"]) == D(19):
                kz81_base += base
                kz81_tax += D(b["BT-117"])
            elif cat == "K":
                kz41 += base
                key = (inv["BT-48"], "L")
                zm[key] = zm.get(key, ZERO) + base
            elif cat == "AE" and inv["BT-1"] in services:
                kz21 += base
                key = (inv["BT-48"], "S")
                zm[key] = zm.get(key, ZERO) + base
            else:
                raise NotReturnable(f"{inv['BT-1']}: category {cat} "
                                    "not modelled")
    whole = lambda x: x.quantize(D(1), rounding=ROUND_DOWN)
    return {"Kz81_base": whole(kz81_base), "Kz81_tax": kz81_tax,
            "Kz41": whole(kz41), "Kz21": whole(kz21),
            "ZM": [ZMRow(v, k, whole(a))
                   for (v, k), a in sorted(zm.items())]}
