"""Procure-to-pay controls: three-way match and duplicate-payment detection."""
import re
from dataclasses import dataclass
from datetime import date
from itertools import combinations

from levy.core.money import D, ZERO


@dataclass(frozen=True)
class POLine:
    po: str
    item: str
    qty: object
    price: object


@dataclass(frozen=True)
class Receipt:
    po: str
    item: str
    qty: object


@dataclass(frozen=True)
class InvoiceLine:
    vendor: str
    invoice: str
    po: str
    item: str
    qty: object
    price: object


def three_way(po_lines, receipts, invoice_lines, price_tol=D("0.02")):
    """Compare what was ordered, received and billed, line by line.

    Returns a list of exceptions; an empty list means the invoice may be approved
    for payment (by a person). Price tolerance is a fraction of the PO price."""
    po = {(l.po, l.item): l for l in po_lines}
    got = {}
    for r in receipts:
        got[(r.po, r.item)] = got.get((r.po, r.item), ZERO) + D(r.qty)
    exc = []
    for l in invoice_lines:
        k = (l.po, l.item)
        if k not in po:
            exc.append((l.invoice, l.item, "no purchase order line"))
            continue
        if D(l.qty) > got.get(k, ZERO):
            exc.append((l.invoice, l.item,
                        f"billed {l.qty} but received {got.get(k, ZERO)}"))
        if D(l.qty) > D(po[k].qty):
            exc.append((l.invoice, l.item, f"billed {l.qty} but ordered {po[k].qty}"))
        p0, p1 = D(po[k].price), D(l.price)
        if abs(p1 - p0) > p0 * price_tol:
            exc.append((l.invoice, l.item, f"price {p1} vs PO {p0}"))
    return exc


def norm_invoice(n: str) -> str:
    """'INV-00123', 'inv 123' and '123' are the same invoice to a fraudster."""
    s = re.sub(r"[^0-9A-Za-z]", "", n or "").upper()
    s = re.sub(r"^(INV|INVOICE|NO)", "", s)
    return s.lstrip("0") or "0"


@dataclass(frozen=True)
class Bill:
    id: str
    vendor: str
    invoice: str
    date: date
    amount: object
    bank: str = ""        # last 4 of the account paid


def duplicates(bills, days: int = 45):
    """Pairs of bills that look like the same obligation paid twice.

    Signals, strongest first: same vendor and normalised invoice number; same vendor,
    same amount within `days`; same amount and invoice number across two vendor
    records (a duplicated vendor master)."""
    out = []
    for a, b in combinations(bills, 2):
        ia, ib = norm_invoice(a.invoice), norm_invoice(b.invoice)
        gap = abs((a.date - b.date).days)
        if a.vendor == b.vendor and ia == ib:
            out.append((a.id, b.id, "same vendor, same invoice number"))
        elif a.vendor == b.vendor and D(a.amount) == D(b.amount) and gap <= days:
            out.append((a.id, b.id, f"same vendor and amount, {gap} days apart"))
        elif a.vendor != b.vendor and ia == ib and D(a.amount) == D(b.amount):
            out.append((a.id, b.id, "same invoice and amount, two vendor records"))
    return out
