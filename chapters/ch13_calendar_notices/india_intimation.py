"""Northbridge India: a proposed prima facie adjustment under s.143(1)(a) (1961 Act) for
AY 2025-26 (synthetic). Employees' provident fund contributions of Rs 3,84,000 were deposited
after the PF Act due date in two months; the tax audit report disclosed it, and after
Checkmate Services (Supreme Court, 2022) the deduction is not available.
Run from code/:  python -m chapters.ch13_calendar_notices.india_intimation
"""
from datetime import date

from levy.core.money import D
from levy.calendar.notices import NoticeCase, verify_india_din

COMM = {"din": "ITBA/CPC/F/143(1)(a)/2026-27/1069442817(1)", "date": date(2026, 11, 4),
        "proposed_disallowance": D(384_000)}
RATE = D("0.25168")


def run(verbose=True):
    ok = verify_india_din(COMM)
    case = NoticeCase("Northbridge India", "IN-143(1)(a)", COMM["date"])
    case.move("verified" if ok else "suspect", "agent", "DIN present" if ok else "no DIN")
    case.move("triaged", "agent", "late employee PF deposits; Form 3CD clause 20(b)")
    case.move("agree", "Rohan Kulkarni", "law settled by Checkmate Services (2022)")
    tax = (COMM["proposed_disallowance"] * RATE).quantize(D("1"))
    out = {"din_ok": ok, "respond_by": case.due, "extra_tax": tax, "state": case.state}
    if verbose:
        print(f"DIN valid: {ok}; respond by {case.due:%d %b %Y}; "
              f"tax on disallowance Rs {tax:,} (before interest)")
    return out


if __name__ == "__main__":
    run()
