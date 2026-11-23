"""Which return an entity files, and when (calendar-year entities, tax year 2025).

Check-the-box (Reg. 301.7701-3): an eligible entity with one owner is disregarded (its activity
goes on the owner's return: Schedule C/E/F for an individual, the parent's return for an
entity) and with two or more owners is a partnership, unless it elects corporate status on Form
8832; any corporation (or an LLC treated as one) may elect S status on Form 2553 if eligible.
A husband-and-wife state-law LLC is a partnership outside community-property states; the
qualified joint venture election (IRC 761(f)) is only for businesses not held through a
state-law entity. Due dates: 1065 and 1120-S on the 15th day of the 3rd month; 1120 and 1040
on the 15th day of the 4th month; Form 990 series on the 15th day of the 5th month; moved to
the next business day (weekends; federal holidays not modelled). Extensions: 6 months (Form
7004; Form 4868 for 1040; Form 8868 for 990).
Form 990 series (gross receipts normally; total assets): 990-N if receipts normally <= $50,000;
990-EZ if receipts < $200,000 and assets < $500,000; otherwise 990.
"""
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Optional

from ..core.money import D


@dataclass
class Entity:
    name: str
    kind: str                      # "llc", "corporation", "sole proprietorship", "exempt"
    owners: int = 1
    owner_type: str = "individual"  # or "corporation"
    elected_8832_corp: bool = False
    elected_2553_s: bool = False
    community_property_spouses: bool = False
    gross_receipts: Decimal = D(0)  # for exempt organisations
    total_assets: Decimal = D(0)


def _bday(d: date) -> date:
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def return_for(e: Entity) -> str:
    if e.kind == "exempt":
        if e.gross_receipts <= 50000:
            return "990-N"
        if e.gross_receipts < 200000 and e.total_assets < 500000:
            return "990-EZ"
        return "990"
    if e.kind == "sole proprietorship":
        return "1040 Schedule C"
    corp = e.kind == "corporation" or e.elected_8832_corp or e.elected_2553_s
    if corp:
        return "1120-S" if e.elected_2553_s else "1120"
    single = e.owners == 1 or e.community_property_spouses
    if single:
        return "owner's 1120 (disregarded)" if e.owner_type == "corporation" \
            else "1040 Schedule C (disregarded)"
    return "1065"


def due_date(form: str, tax_year: int = 2025) -> date:
    y = tax_year + 1
    if form in ("1065", "1120-S"):
        return _bday(date(y, 3, 15))
    if form.startswith("990"):
        return _bday(date(y, 5, 15))
    return _bday(date(y, 4, 15))     # 1120, 1040 and disregarded entities on them
