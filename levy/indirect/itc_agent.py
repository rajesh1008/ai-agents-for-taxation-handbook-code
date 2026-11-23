"""India GST: from a GSTR-2B reconciliation to a month's work list.

Rules applied (checked 16 Nov 2026 IST):
- CGST Act s.16(2): credit needs the invoice, its appearance in
  GSTR-2B (cl. (aa)), receipt of goods or services (cl. (b)), and
  the supplier's payment of the tax.
- s.16(4): no credit for an invoice of a financial year after
  30 November following the end of that year (or the annual return,
  if earlier; not modelled).
- Rule 37A: credit taken on an invoice whose supplier has not filed
  GSTR-3B by 30 September after the year ends is reversed by 30
  November; re-availed when the supplier files.
- IMS: accepting, rejecting or keeping an invoice pending changes
  the credit, so every IMS action is a person's (FILE effect).
The agent proposes; it never acts in IMS or files GSTR-3B.
"""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Dict, List

from ..core.money import ZERO
from .gst import Invoice, ReconRow


def fy_of(d: date) -> int:
    """Financial year by its starting calendar year (Apr-Mar)."""
    return d.year if d.month >= 4 else d.year - 1


def s16_4_deadline(invoice_date: date) -> date:
    return date(fy_of(invoice_date) + 1, 11, 30)


def rule_37a_dates(invoice_date: date):
    y = fy_of(invoice_date) + 1
    return date(y, 9, 30), date(y, 11, 30)


@dataclass
class Action:
    number: str
    supplier: str
    status: str
    claim: Decimal
    ims: str                 # proposal for a person
    owner: str
    follow_up: str = ""
    deadline: str = ""
    reasons: List[str] = field(default_factory=list)


def plan(rows: List[ReconRow], books: List[Invoice],
         gstr2b: List[Invoice], received: Dict[str, bool],
         today: date) -> List[Action]:
    by_no = {i.number: i for i in books + gstr2b}
    out = []
    for r in rows:
        inv = by_no[r.number]
        a = Action(r.number, r.supplier_gstin, r.status, ZERO,
                   "no IMS action (not in 2B)", "tax team")
        bar = s16_4_deadline(inv.date)
        if r.status == "MISSING_IN_2B":
            a.follow_up = "ask supplier to report it in GSTR-1"
            a.reasons.append("s.16(2)(aa): not in GSTR-2B")
            a.deadline = f"s.16(4) last date {bar.isoformat()}"
        elif r.status == "MISSING_IN_BOOKS":
            a.ims = "person: reject in IMS unless receipt is proved"
            a.follow_up = "ask purchasing whether it was ordered"
            a.reasons.append("in GSTR-2B but not in purchase register")
        else:
            claim = r.itc_claimable
            if today > bar:
                a.ims = "person: decide (credit time-barred)"
                a.reasons.append(f"s.16(4): barred after "
                                 f"{bar.isoformat()}")
                claim = ZERO
            elif not received.get(r.number, False):
                a.ims = "person: keep pending until goods received"
                a.reasons.append("s.16(2)(b): goods not received")
                claim = ZERO
            else:
                a.ims = "person: accept"
                if r.status == "MISMATCH":
                    a.follow_up = "ask supplier to amend GSTR-1"
                    a.reasons.append(f"claim the lower amount: "
                                     f"{r.detail}")
                f, rev = rule_37a_dates(inv.date)
                a.deadline = (f"Rule 37A watch: supplier GSTR-3B by "
                              f"{f.isoformat()}, else reverse by "
                              f"{rev.isoformat()}")
            a.claim = claim
        out.append(a)
    return out


def claim_by_head(actions: List[Action], books: List[Invoice],
                  gstr2b: List[Invoice]) -> Dict[str, Decimal]:
    """Split each claim across IGST/CGST/SGST using the lower of the
    books and GSTR-2B amounts for that head."""
    b = {i.number: i for i in books}
    g = {i.number: i for i in gstr2b}
    heads = {"IGST": ZERO, "CGST": ZERO, "SGST": ZERO}
    for a in actions:
        if a.claim == ZERO:
            continue
        for h in heads:
            heads[h] += min(getattr(b[a.number], h.lower()),
                            getattr(g[a.number], h.lower()))
    return heads
