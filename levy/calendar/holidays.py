"""US legal holidays for deadline arithmetic.

IRC 7503: when the last day for an act falls on a Saturday, Sunday or legal holiday, the act is
timely if performed on the next day that is none of these. 'Legal holiday' includes holidays
in the District of Columbia (so DC Emancipation Day, 16 April, counts) and statewide holidays in
the state where the return must be filed (not modelled here; pass extra dates if needed).

Federal holidays (5 U.S.C. 6103): New Year's Day (1 Jan), Martin Luther King Jr. Day (3rd Mon
Jan), Washington's Birthday (3rd Mon Feb), Memorial Day (last Mon May), Juneteenth (19 Jun),
Independence Day (4 Jul), Labor Day (1st Mon Sep), Columbus Day (2nd Mon Oct), Veterans Day
(11 Nov), Thanksgiving (4th Thu Nov), Christmas (25 Dec). A fixed-date holiday on a Saturday is
observed on the Friday before; on a Sunday, the Monday after. DC Emancipation Day follows the
same observance rule.
"""
from datetime import date, timedelta
from typing import Dict


def _nth_weekday(year, month, weekday, n):
    d = date(year, month, 1)
    d += timedelta(days=(weekday - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _last_weekday(year, month, weekday):
    d = date(year, month + 1, 1) - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def _observed(d: date) -> date:
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def legal_holidays(year: int) -> Dict[date, str]:
    MON, THU = 0, 3
    fixed = {"New Year's Day": date(year, 1, 1), "Juneteenth": date(year, 6, 19),
             "Independence Day": date(year, 7, 4), "Veterans Day": date(year, 11, 11),
             "Christmas Day": date(year, 12, 25),
             "DC Emancipation Day": date(year, 4, 16)}
    out = {_observed(d): name for name, d in fixed.items()}
    # New Year's Day of the following year observed on 31 Dec of this year
    ny = date(year + 1, 1, 1)
    if ny.weekday() == 5:
        out[date(year, 12, 31)] = "New Year's Day (observed)"
    out[_nth_weekday(year, 1, MON, 3)] = "Martin Luther King Jr. Day"
    out[_nth_weekday(year, 2, MON, 3)] = "Washington's Birthday"
    out[_last_weekday(year, 5, MON)] = "Memorial Day"
    out[_nth_weekday(year, 9, MON, 1)] = "Labor Day"
    out[_nth_weekday(year, 10, MON, 2)] = "Columbus Day"
    out[_nth_weekday(year, 11, THU, 4)] = "Thanksgiving Day"
    return {d: n for d, n in out.items() if d.year == year}


def is_business_day(d: date, extra=()) -> bool:
    return d.weekday() < 5 and d not in legal_holidays(d.year) and d not in extra
