"""Ashgrove's 2027 calendar: US dates moved under IRC 7503, and India's first year under the
2025 Act. Run from code/:  python -m chapters.ch13_calendar_notices.calendar_2027
"""
from levy.calendar.deadlines import us_calendar, india_calendar_2027


def run(verbose=True):
    rows = us_calendar(2027) + india_calendar_2027()
    rows.sort(key=lambda d: d.due)
    if verbose:
        for d in rows:
            print(f"{d.due:%a %d %b %Y}  {d.jurisdiction}  {d.item:<52} {d.note}")
    return rows


if __name__ == "__main__":
    run()
