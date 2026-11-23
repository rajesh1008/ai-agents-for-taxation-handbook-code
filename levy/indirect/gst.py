"""India GST: GSTIN check, tax split by place of supply, e-invoice and e-way bill tests, IRN,
input tax credit (ITC) utilisation, and purchase-register reconciliation to GSTR-2B.

Dated 15 Nov 2026 (IST); sources in the chapter.
- Supply within a state: CGST + SGST, half the rate each; between states (or to/from an SEZ):
  IGST at the full rate (IGST Act s.7-8). Place of supply of goods moved: where the movement
  ends (IGST Act s.10(1)(a)). Rates come from the client's HSN rate master (rates were
  rationalised from 22 Sep 2025, principally to 5% and 18%, with 40% for a few goods);
  Levy does not decide rates.
- E-invoicing: required when aggregate turnover in any year from 2017-18 exceeds Rs 5 crore;
  from 1 Apr 2025, taxpayers with AATO of Rs 10 crore or more must report to the IRP within
  30 days of the document date. The IRP returns an Invoice Reference Number (IRN): a SHA-256
  hash of supplier GSTIN, financial year (YYYY-YY), document type (INV/CRN/DBN) and
  document number. Levy computes it only to detect duplicates before upload.
- E-way bill: generally required for movement of goods with consignment value over
  Rs 50,000 (exceptions and state rules not modelled).
- ITC utilisation (CGST Act s.49, 49A, 49B; Rule 88A): IGST credit first against IGST, then
  against CGST and SGST in any order (Levy covers the larger
  shortfall first, so no cash is paid while credit is idle); CGST and SGST credit only after IGST
  credit is exhausted; CGST credit never pays SGST and vice versa; each may pay IGST.
- GSTR-2B is a static statement of ITC generated on the 14th of the following month, after
  the recipient's actions in the Invoice Management System (IMS). ITC needs the supplier's
  invoice in GSTR-2B (s.16(2)(aa)); the time limit is 30 November after the financial year
  (s.16(4)).
"""
import hashlib
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Dict, List, Tuple

from ..core.money import D, ZERO, cents

_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
CRORE = D(10000000)
EINVOICE_TURNOVER = 5 * CRORE
IRP_30_DAY_TURNOVER = 10 * CRORE
EWAY_THRESHOLD = D(50000)


def gstin_check_char(first14: str) -> str:
    total = 0
    for i, ch in enumerate(first14):
        product = _CHARS.index(ch) * (1 if i % 2 == 0 else 2)
        total += product // 36 + product % 36
    return _CHARS[(36 - total % 36) % 36]


def gstin_valid(g: str) -> bool:
    g = g.strip().upper()
    if len(g) != 15 or not g[:2].isdigit() or not all(c in _CHARS for c in g):
        return False
    return g[14] == gstin_check_char(g[:14])


def state_code(gstin: str) -> str:
    return gstin[:2]


def fy(d: date) -> str:
    start = d.year if d.month >= 4 else d.year - 1
    return f"{start}-{str(start + 1)[2:]}"


def irn(gstin: str, d: date, doc_type: str, doc_no: str) -> str:
    return hashlib.sha256(f"{gstin}{fy(d)}{doc_type}{doc_no}".encode()).hexdigest()


def split(supplier_gstin: str, place_of_supply_state: str, taxable: Decimal,
          rate: Decimal) -> Dict[str, Decimal]:
    if state_code(supplier_gstin) == place_of_supply_state:
        half = cents(taxable * rate / 2)
        return {"CGST": half, "SGST": half, "IGST": ZERO}
    return {"CGST": ZERO, "SGST": ZERO, "IGST": cents(taxable * rate)}


def einvoice_required(max_aggregate_turnover: Decimal) -> bool:
    return max_aggregate_turnover > EINVOICE_TURNOVER


def irp_deadline_applies(aato: Decimal) -> bool:
    return aato >= IRP_30_DAY_TURNOVER


def eway_bill_required(consignment_value: Decimal) -> bool:
    return consignment_value > EWAY_THRESHOLD


def utilise(liability: Dict[str, Decimal], credit: Dict[str, Decimal],
            strategy: str = "minimise_cash"
            ) -> Tuple[List[Tuple[str, str, Decimal]], Dict[str, Decimal], Dict[str, Decimal]]:
    """Set off ITC against output tax under Rule 88A. Returns (set-offs, cash, credit left).

    IGST credit goes first to IGST. What is left may go to CGST and SGST in any order; with
    strategy "minimise_cash" it goes first to the head whose own credit falls shorter, so no
    cash is paid while usable credit sits idle. "cgst_first" is the naive order, kept to
    show the difference.
    """
    due = {k: D(liability.get(k, 0)) for k in ("IGST", "CGST", "SGST")}
    left = {k: D(credit.get(k, 0)) for k in ("IGST", "CGST", "SGST")}
    steps = []

    def use(src, dst, cap=None):
        amt = min(left[src], due[dst])
        if cap is not None:
            amt = min(amt, cap)
        if amt > 0:
            left[src] -= amt
            due[dst] -= amt
            steps.append((src, dst, amt))

    use("IGST", "IGST")
    if strategy == "minimise_cash":
        short = {h: max(ZERO, due[h] - left[h]) for h in ("CGST", "SGST")}
        for h in sorted(short, key=lambda h: -short[h]):
            use("IGST", h, cap=short[h])
    use("IGST", "CGST")
    use("IGST", "SGST")
    use("CGST", "CGST")
    use("CGST", "IGST")
    use("SGST", "SGST")
    use("SGST", "IGST")
    return steps, due, left


@dataclass
class Invoice:
    supplier_gstin: str
    number: str
    date: date
    taxable: Decimal
    igst: Decimal = ZERO
    cgst: Decimal = ZERO
    sgst: Decimal = ZERO

    @property
    def tax(self) -> Decimal:
        return self.igst + self.cgst + self.sgst


@dataclass
class ReconRow:
    supplier_gstin: str
    number: str
    status: str            # MATCHED, MISMATCH, MISSING_IN_2B, MISSING_IN_BOOKS
    itc_claimable: Decimal
    detail: str = ""


def _key(inv: Invoice) -> Tuple[str, str]:
    norm = inv.number.upper().replace(" ", "").lstrip("0")
    return inv.supplier_gstin.upper(), norm


def reconcile(books: List[Invoice], gstr2b: List[Invoice], tolerance: Decimal = D(1)
              ) -> List[ReconRow]:
    """Match the purchase register to GSTR-2B. ITC is claimable only for invoices in 2B, and
    at most the lower of the two tax amounts when they differ beyond the tolerance."""
    b2b = {_key(i): i for i in gstr2b}
    rows, seen = [], set()
    for inv in books:
        k = _key(inv)
        other = b2b.get(k)
        if other is None:
            rows.append(ReconRow(inv.supplier_gstin, inv.number, "MISSING_IN_2B", ZERO,
                                 "follow up with supplier; ITC deferred until it appears"))
            continue
        seen.add(k)
        diffs = []
        if abs(inv.taxable - other.taxable) > tolerance:
            diffs.append(f"taxable {inv.taxable} vs {other.taxable}")
        for head in ("igst", "cgst", "sgst"):
            a, b = getattr(inv, head), getattr(other, head)
            if abs(a - b) > tolerance:
                diffs.append(f"{head.upper()} {a} vs {b}")
        if inv.date != other.date:
            diffs.append(f"date {inv.date} vs {other.date}")
        if diffs:
            rows.append(ReconRow(inv.supplier_gstin, inv.number, "MISMATCH",
                                 min(inv.tax, other.tax), "; ".join(diffs)))
        else:
            rows.append(ReconRow(inv.supplier_gstin, inv.number, "MATCHED", inv.tax))
    for k, other in b2b.items():
        if k not in seen:
            rows.append(ReconRow(other.supplier_gstin, other.number, "MISSING_IN_BOOKS", ZERO,
                                 "not in purchase register: verify receipt before claiming"))
    return rows


def rate_on_change(supplied: date, invoiced: date, paid: date, change: date,
                   old: Decimal, new: Decimal) -> Tuple[Decimal, str]:
    """CGST Act s.14: the rate when a rate changes. 'Before' means before the change date.

    Supply before the change: new rate only if invoice AND payment are on or after it
    (time of supply = the earlier of the two); otherwise old rate.
    Supply on or after the change: old rate only if invoice AND payment are both before it;
    otherwise new rate. (In effect, two of the three events decide.)
    """
    before = lambda d: d < change
    if before(supplied):
        if not before(invoiced) and not before(paid):
            return new, "s.14(a)(i): supplied before; invoice and payment after"
        if before(invoiced) and not before(paid):
            return old, "s.14(a)(ii): supplied and invoiced before; paid after"
        if before(paid) and not before(invoiced):
            return old, "s.14(a)(iii): supplied and paid before; invoiced after"
        return old, "all three before the change"
    if before(invoiced) and before(paid):
        return old, "s.14(b)(ii): supplied after; invoice and payment before"
    if before(invoiced):
        return new, "s.14(b)(i): supplied and paid after; invoiced before"
    if before(paid):
        return new, "s.14(b)(iii): supplied and invoiced after; paid before"
    return new, "all three after the change"
