"""India TDS checks for a quarterly statement (Forms 138 and 140), tax year 2027-28.

Sources (saved in chapters/ch31_payroll_agents/sources/in_tds_2026_extract.txt):
- Deposit (rule 218(2), Income-tax Rules, 2026): by the 7th of the month after the
  deduction; for March, by 30 April.
- Statements (rule 219): Q1 by 31 July, Q2 31 October, Q3 31 January, Q4 31 May.
  Certificates in Form 131 within 15 days after (15 August for Q1).
- Rates (section 393(1) Table of the Income-tax Act, 2025), for a company payer:
  6(i) contract work 1% to an individual or HUF, 2% otherwise, Rs 30,000 a sum or
  Rs 1,00,000 in the year; 6(iii) professional fees 10%, technical fees 2%,
  Rs 50,000; 2(ii) rent of land or building 10%, plant or machinery 2%, Rs 50,000
  for a month.
- No valid PAN (section 397(2)(b)(i)): the higher of the specified rate and 20%.
Interest on late deposit and late-filing fees are flagged, not computed.
"""
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import List

from levy.core.money import D, ZERO

PAN = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
RULES = {   # code: (rate for individual/HUF, rate for others, single, aggregate)
    "contract": (D("0.01"), D("0.02"), D(30000), D(100000)),
    "professional": (D("0.10"), D("0.10"), None, D(50000)),
    "technical": (D("0.02"), D("0.02"), None, D(50000)),
    "rent_building": (D("0.10"), D("0.10"), D(50000), None),   # per month
    "rent_plant": (D("0.02"), D("0.02"), D(50000), None),
}
NO_PAN_RATE = D("0.20")


@dataclass(frozen=True)
class Row:
    id: str
    deductee: str
    pan: str
    individual: bool
    code: str
    paid_on: date
    amount: Decimal
    tds: Decimal
    challan: str


@dataclass(frozen=True)
class Challan:
    id: str
    deposited_on: date
    amount: Decimal
    for_month: int


def rupees(x) -> Decimal:
    return D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def deposit_due(deduction: date) -> date:
    if deduction.month == 3:
        return date(deduction.year, 4, 30)
    y, m = (deduction.year + 1, 1) if deduction.month == 12 else (deduction.year,
                                                                   deduction.month + 1)
    return date(y, m, 7)


def required(rows: List[Row], prior_ytd=None) -> dict:
    """Expected TDS per row, applying thresholds on the running aggregate."""
    agg = defaultdict(lambda: ZERO, prior_ytd or {})
    out = {}
    for r in sorted(rows, key=lambda x: (x.paid_on, x.id)):
        ind, oth, single, aggregate = RULES[r.code]
        rate = ind if r.individual else oth
        key = (r.pan or r.deductee, r.code)
        before = agg[key]
        agg[key] += D(r.amount)
        if r.code.startswith("rent"):
            due = D(r.amount) > single
            base = D(r.amount)
        else:
            crossed = aggregate is not None and agg[key] > aggregate
            due = (single is not None and D(r.amount) > single) or crossed
            # when the aggregate is first crossed, tax the earlier payments too
            base = agg[key] if (crossed and before <= aggregate and
                                not (single is not None and D(r.amount) > single)) \
                else D(r.amount)
        if not PAN.match(r.pan or ""):
            rate = max(rate, NO_PAN_RATE)
        out[r.id] = {"rate": rate, "base": base if due else ZERO,
                     "expected": rupees(base * rate) if due else ZERO}
    return out


def check(rows: List[Row], challans: List[Challan], prior_ytd=None) -> List[dict]:
    """Defects a quarterly statement would carry, with the row or challan they belong to."""
    exp = required(rows, prior_ytd)
    ch = {c.id: c for c in challans}
    found = []
    for r in rows:
        if r.pan and not PAN.match(r.pan):
            found.append({"ref": r.id, "defect": "invalid PAN format"})
        if not r.pan:
            found.append({"ref": r.id, "defect": "no PAN"})
        if D(r.tds) < exp[r.id]["expected"]:
            found.append({"ref": r.id, "defect": f"short deduction: {r.tds} vs "
                          f"{exp[r.id]['expected']} at {exp[r.id]['rate']:%}"})
        c = ch.get(r.challan)
        if D(r.tds) == ZERO:
            continue
        if c is None:
            found.append({"ref": r.id, "defect": "challan not found"})
        elif c.deposited_on > deposit_due(r.paid_on):
            found.append({"ref": r.id, "defect": f"late deposit: due "
                          f"{deposit_due(r.paid_on)}, paid {c.deposited_on}"})
    alloc = defaultdict(lambda: ZERO)
    for r in rows:
        alloc[r.challan] += D(r.tds)
    for cid, amt in alloc.items():
        if cid in ch and ch[cid].amount < amt:
            found.append({"ref": cid, "defect": f"challan short: {ch[cid].amount} "
                          f"deposited, {amt} claimed"})
    return found
