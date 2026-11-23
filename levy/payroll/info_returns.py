"""Which vendors get a Form 1099-NEC or 1099-MISC, and which need a W-9 first.

Rules encoded (IRS "Am I required to file a Form 1099 or other information return?",
General Instructions for Certain Information Returns; checked 15 Nov 2026 IST):
- Threshold for nonemployee compensation and rents: $600 for payments made before
  2026; $2,000 for payments made in 2026 (indexed after 2026).
- Payments made by credit or debit card or through a payment settlement entity are
  reported by that entity on Form 1099-K, not by the payer on 1099-NEC/MISC.
- Payments to corporations are generally exempt, except attorneys' fees and medical
  and health care payments.
- No TIN on file: backup withholding at 24% and a W-9 request before paying.
Royalties ($10 threshold), fishing, crop insurance and other boxes are out of scope.
"""
import re
from collections import defaultdict
from dataclasses import dataclass

from levy.core.money import D, ZERO

BACKUP_RATE = D("0.24")


def threshold(year: int):
    return D(600) if year <= 2025 else D(2000)


@dataclass(frozen=True)
class Vendor:
    id: str
    name: str
    kind: str            # individual | llc_single | partnership | corporation | llc_c | llc_s
    tin: str = ""
    category: str = "services"   # services | rent | goods | attorney | medical
    w9_on_file: bool = False


@dataclass(frozen=True)
class Payment:
    vendor: str
    date: str
    amount: object
    method: str          # check | ach | card | paypal_goods_services | cash


def tin_ok(tin: str) -> bool:
    """Format only (9 digits, not all zeros). Real validation is IRS TIN Matching."""
    d = re.sub(r"\D", "", tin or "")
    return len(d) == 9 and d != "000000000" and not d.startswith("000")


def determine(vendors, payments, year: int):
    """Return one decision per vendor: form, reportable amount and reasons."""
    by = defaultdict(lambda: {"reportable": ZERO, "excluded_1099k": ZERO})
    for p in payments:
        if not p.date.startswith(str(year)):
            continue
        key = "excluded_1099k" if p.method in ("card", "paypal_goods_services") else "reportable"
        by[p.vendor][key] += D(p.amount)
    out = []
    for v in vendors:
        amt = by[v.id]["reportable"]
        why, form = [], None
        corp = v.kind in ("corporation", "llc_c", "llc_s")
        if v.category == "goods":
            why.append("goods, not services")
        elif corp and v.category not in ("attorney", "medical"):
            why.append("corporation (exempt)")
        elif v.category == "attorney" and amt > ZERO:
            form = "1099-NEC" if amt >= threshold(year) else None
            why.append("attorney fees: reportable even if incorporated")
        elif amt >= threshold(year):
            form = "1099-MISC" if v.category in ("rent", "medical") else "1099-NEC"
        else:
            why.append(f"below ${threshold(year):,} threshold")
        if by[v.id]["excluded_1099k"]:
            why.append(f"${by[v.id]['excluded_1099k']:,} paid by card/PSE: on their 1099-K")
        need_w9 = (not v.w9_on_file) or not tin_ok(v.tin)
        out.append({"vendor": v.name, "form": form, "amount": amt, "why": why,
                    "need_w9": need_w9,
                    "backup_withholding_risk": bool(form and need_w9)})
    return out
