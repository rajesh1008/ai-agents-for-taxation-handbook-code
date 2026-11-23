"""Deadline engine: statutory dates moved under IRC 7503, the 2027 calendar, and response
windows counted from a notice date.

Every date carries its source. India and UK dates are not moved by US holidays; India's
portal rules and CBDT extensions (for example Circular 07/2026) are applied as data, never
assumed.
"""
from dataclasses import dataclass
from datetime import date, timedelta
from typing import List

from .holidays import is_business_day, legal_holidays


def next_business_day(d: date, extra=()) -> date:
    while not is_business_day(d, extra):
        d += timedelta(days=1)
    return d


def why_moved(d: date) -> str:
    if d.weekday() >= 5:
        return d.strftime("%A")
    return legal_holidays(d.year).get(d, "")


@dataclass
class Deadline:
    statutory: date
    item: str
    who: str
    source: str
    jurisdiction: str = "US"

    @property
    def due(self) -> date:
        return next_business_day(self.statutory) if self.jurisdiction == "US" \
            else self.statutory

    @property
    def note(self) -> str:
        if self.due == self.statutory:
            return ""
        steps, d = [], self.statutory
        while d < self.due:
            steps.append(why_moved(d))
            d += timedelta(days=1)
        return "moved: " + ", ".join(s for s in steps if s)


def us_calendar(year: int) -> List[Deadline]:
    """Calendar-year filers; returns for tax year year-1, estimates for year."""
    ty = year - 1
    return [
        Deadline(date(year, 1, 15), f"Q4 {ty} estimated tax (1040-ES)", "individuals",
                 "IRC 6654(c)"),
        Deadline(date(year, 1, 31), f"W-2, 1099-NEC for {ty}; Forms 941 Q4, 940",
                 "employers, payers", "IRC 6071; Reg. 31.6071(a)-1"),
        Deadline(date(year, 2, 15), "1099-B, 1099-DIV, 1099-INT statements (brokers)",
                 "brokers", "IRC 6045(b)"),
        Deadline(date(year, 3, 15), f"1065, 1120-S for {ty}; Form 2553 for {year}",
                 "partnerships, S corps", "IRC 6072(b); 1362(b)"),
        Deadline(date(year, 3, 31), "1099s e-filed with IRS (other than NEC)", "payers",
                 "IRC 6071(b)"),
        Deadline(date(year, 4, 15), f"1040, 1120 for {ty}; 4868/7004; Q1 {year} estimates",
                 "individuals, C corps", "IRC 6072(a); 6654; 6655"),
        Deadline(date(year, 6, 15), f"Q2 {year} estimated tax", "individuals, C corps",
                 "IRC 6654; 6655"),
        Deadline(date(year, 9, 15), f"Q3 {year} estimates; extended 1065, 1120-S",
                 "all", "IRC 6654; 6081"),
        Deadline(date(year, 10, 15), f"Extended 1040 and 1120 for {ty}",
                 "individuals, C corps", "IRC 6081; Reg. 1.6081-3, -4"),
        Deadline(date(year + 1, 1, 15), f"Q4 {year} estimated tax (1040-ES)",
                 "individuals", "IRC 6654(c)"),
    ]


def india_calendar_2027() -> List[Deadline]:
    """Tax year 2026-27, the first under the Income-tax Act, 2025 (s.263(1)(c) as substituted
    by the Finance Act, 2026). CBDT may extend any date by circular; check before relying."""
    J = "IN"
    return [
        Deadline(date(2027, 3, 15), "Advance tax, final instalment, TY 2026-27", "all",
                 "Income-tax Act 2025", J),
        Deadline(date(2027, 4, 30), "TDS deducted in March 2027 deposited", "deductors",
                 "Income-tax Rules 2026", J),
        Deadline(date(2027, 7, 31), "Return, non-business individuals, TY 2026-27",
                 "individuals", "s.263(1)(c) Sl. 4", J),
        Deadline(date(2027, 8, 31), "Return, business without audit", "non-audit business",
                 "s.263(1)(c) Sl. 3", J),
        Deadline(date(2027, 10, 31), "Return, companies and audited cases (no TP)",
                 "companies", "s.263(1)(c) Sl. 2", J),
        Deadline(date(2027, 11, 30), "Return where a TP report (s.172) is required",
                 "TP cases", "s.263(1)(c) Sl. 1", J),
    ]


def respond_by(notice_date: date, days: int) -> date:
    """Calendar days from the notice date; the last day moves under IRC 7503."""
    return next_business_day(notice_date + timedelta(days=days))
