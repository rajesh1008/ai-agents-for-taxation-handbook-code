"""Notice triage: fields a person or model extracts, and the deadline code computes from them.

The deadline is never taken from a model. It comes from `levy.calendar.notices.deadline`,
which counts from the notice date (not the arrival date) and applies IRC 7503 for US
notices. A notice that prints its own last day (the 90-day letter) is checked against the
computed date, and the later of the two controls only where the statute says so (6213(a)).
"""
import re
from decimal import Decimal
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

from ..calendar.notices import NOTICES, deadline
from ..calendar.holidays import is_business_day

FAKE_SIGNS = [
    (r"gift card|itunes|google play card|steam card", "asks for payment by gift card"),
    (r"bitcoin|crypto(currency)? wallet|usdt", "asks for payment in cryptocurrency"),
    (r"arrest|police will|warrant", "threatens arrest"),
    (r"whatsapp|telegram", "arrives by messaging app"),
    (r"click (the|this) link to pay|pay now at http", "pays through a link in the message"),
]
DIN = re.compile(r"\bDIN\s*[:\-]?\s*[A-Z0-9/()-]{12,}")   # present and well formed


@dataclass
class Fields:
    code: Optional[str]
    notice_date: Optional[date]
    period: Optional[str]
    amount: Optional[str]
    abroad: bool = False
    printed_last_day: Optional[date] = None


def response_by(f: Fields) -> Optional[date]:
    """Deadline computed by code from the extracted fields."""
    if not f.code or f.code not in NOTICES or not f.notice_date:
        return None
    if f.code == "CP14" and _amount(f.amount) >= 100000:
        return _business_days(f.notice_date, 10)    # CP14: 10 business days at $100,000+
    d = deadline(f.code, f.notice_date, abroad=f.abroad)
    if f.code == "CP3219A" and f.printed_last_day and d and f.printed_last_day > d:
        return f.printed_last_day        # s.6213(a): a later date specified in the notice
    return d


def _amount(a) -> Decimal:
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(a or ""))
    return Decimal(m.group(0).replace(",", "")) if m else Decimal(0)


def _business_days(start: date, n: int) -> date:
    d, k = start, 0
    while k < n:
        d += timedelta(days=1)
        k += is_business_day(d)
    return d


def suspicion(text: str, india: bool) -> list:
    """Reasons to treat a notice as suspect. An empty list is not proof that it is real;
    authenticity is confirmed against the authority's own records (Chapter 13)."""
    t = text.lower()
    out = [why for pat, why in FAKE_SIGNS if re.search(pat, t)]
    if india and not DIN.search(text):
        out.append("no valid DIN (CBDT Circular 19/2019)")
    return out
