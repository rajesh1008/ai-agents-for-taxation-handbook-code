"""Exemption certificates: fields, validation and lifecycle.

Fields follow the Streamlined Sales and Use Tax Agreement Certificate
of Exemption (SST form F0003): section 1 single purchase (with an
invoice or purchase order number) or blanket; section 2 purchaser
and seller; section 3 type of business (01-20); section 4 reason
(A-M); identification number per state; signature (not required if
provided electronically). A blanket certificate stays in force while
the buyer makes at least one purchase in any consecutive twelve
months (F0003 buyer instructions, section 1). Checked 16 Nov 2026.

Validation is deterministic. A model may read a PDF into a
CertificateFields; it never decides whether the certificate is good.
"""
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional

REASONS = {
    "A": "federal government", "B": "state or local government",
    "C": "tribal government", "D": "foreign diplomat",
    "E": "charitable organization", "F": "religious organization",
    "G": "resale", "H": "agricultural production",
    "I": "industrial production/manufacturing",
    "J": "direct pay permit", "K": "direct mail",
    "L": "other", "M": "educational organization",
}
NEEDS_NAME = {"A", "B", "C"}          # department, government name
SST_FORM_STATES = {"IN", "MI", "OH"}  # of the states Levy models


@dataclass
class CertificateFields:
    purchaser: str = ""
    purchaser_address: str = ""
    seller: str = ""
    single_purchase: bool = False
    invoice_number: str = ""
    business_type: str = ""            # "01".."20"
    reason: str = ""                   # "A".."M"
    reason_detail: str = ""            # name for A-C, text for L
    state_ids: Dict[str, str] = field(default_factory=dict)
    signed: bool = False
    electronic: bool = False
    date_signed: Optional[date] = None


def validate(c: CertificateFields, sale_state: str,
             claimed_reason: str) -> List[str]:
    """Defects that stop the seller relying on the certificate for
    a sale sourced to sale_state. Empty list: acceptable on its
    face (good faith still applies)."""
    d = []
    if sale_state not in SST_FORM_STATES:
        d.append(f"F0003 not modelled for {sale_state}")
    if not c.purchaser.strip() or not c.purchaser_address.strip():
        d.append("section 2: purchaser name or address missing")
    if not c.seller.strip():
        d.append("section 2: seller missing")
    if c.single_purchase and not c.invoice_number.strip():
        d.append("section 1: single purchase without invoice or PO")
    if not (c.business_type.isdigit()
            and 1 <= int(c.business_type) <= 20):
        d.append("section 3: type of business missing")
    if c.reason not in REASONS:
        d.append("section 4: no reason for exemption")
    else:
        if c.reason in NEEDS_NAME and not c.reason_detail.strip():
            d.append(f"section 4: reason {c.reason} needs a name")
        if c.reason == "L" and not c.reason_detail.strip():
            d.append("section 4: reason L (other) not explained")
        if REASONS[c.reason] != claimed_reason:
            d.append(f"reason {c.reason} ({REASONS[c.reason]}) does "
                     f"not fit a sale claimed as {claimed_reason}")
    sid = c.state_ids.get(sale_state, "").strip()
    if not sid:
        d.append(f"no ID number for {sale_state}")
    elif c.reason == "G" and sid.lower() == "no id required":
        d.append("resale requires an ID number")
    if not (c.signed or c.electronic):
        d.append("unsigned paper certificate")
    return d


# ---- lifecycle -------------------------------------------------------
STATES = ("REQUESTED", "RECEIVED", "VALID", "REJECTED", "LAPSED",
          "REVOKED", "CONSUMED")
TRANSITIONS = {
    ("REQUESTED", "received"): "RECEIVED",
    ("RECEIVED", "validated"): "VALID",
    ("RECEIVED", "rejected"): "REJECTED",
    ("REJECTED", "re_requested"): "REQUESTED",
    ("VALID", "no_purchase_12m"): "LAPSED",
    ("VALID", "revoked"): "REVOKED",
    ("VALID", "single_used"): "CONSUMED",
    ("LAPSED", "re_requested"): "REQUESTED",
}


class LifecycleError(Exception):
    pass


@dataclass
class CertificateCase:
    buyer: str
    state: str = "REQUESTED"
    log: List[tuple] = field(default_factory=list)

    def fire(self, event: str, on: date, who: str, note: str = ""):
        nxt = TRANSITIONS.get((self.state, event))
        if nxt is None:
            raise LifecycleError(f"{event} not allowed in {self.state}")
        self.log.append((on.isoformat(), self.state, event, nxt,
                         who, note))
        self.state = nxt
        return nxt


def months_between(a: date, b: date) -> int:
    return (b.year - a.year) * 12 + (b.month - a.month) - (
        1 if b.day < a.day else 0)


def blanket_lapsed(last_purchase: date, on: date) -> bool:
    """True once twelve consecutive months pass with no purchase."""
    return months_between(last_purchase, on) >= 12
