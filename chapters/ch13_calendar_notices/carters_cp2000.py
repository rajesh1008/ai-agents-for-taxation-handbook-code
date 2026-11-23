"""The Carters' CP2000 for tax year 2024 (synthetic): a 1099-B the 2024 return omitted.

James sold 160 RSU shares in a sell-to-cover on the vest date. The broker reported proceeds
of $14,620 with no basis (box 1e blank). The IRS proposes tax on the full proceeds; the true
basis is the vest-date value already in W-2 box 1. Run from code/:
    python -m chapters.ch13_calendar_notices.carters_cp2000
"""
from datetime import date

from levy.core.money import D, cents
from levy.calendar.notices import NoticeCase
from levy.calendar.penalties import interest

NOTICE_DATE = date(2026, 11, 2)
PROCEEDS = D(14_620)
SHARES, VEST_FMV = 160, D("89.10")
MARGINAL = D("0.24") + D("0.038")      # 24% bracket plus net investment income tax
RETURN_DUE = date(2025, 4, 15)
PAY_BY = date(2026, 12, 2)


def run(verbose=True):
    basis = SHARES * VEST_FMV
    gain = PROCEEDS - basis
    proposed = cents(PROCEEDS * MARGINAL)
    correct = cents(gain * MARGINAL)
    # accuracy penalty applies only to a substantial understatement (> greater of $5,000 or
    # 10% of correct tax); neither amount reaches $5,000
    case = NoticeCase("Carters", "CP2000", NOTICE_DATE)
    case.move("verified", "agent", "notice matched to IRS online account; letter id checked")
    case.move("triaged", "agent", "1099-B omitted; basis missing; W-2 box 14 RSU")
    case.move("partly_agree", "Rebecca Lang", "agree $364 gain, not $14,620")
    owed_interest = interest(correct, RETURN_DUE, PAY_BY)
    out = {"basis": basis, "gain": gain, "proposed": proposed, "correct": correct,
           "interest_to_pay_by": owed_interest, "respond_by": case.due, "state": case.state}
    if verbose:
        print(f"Proceeds {PROCEEDS:,}  basis {basis:,}  gain {gain:,}")
        print(f"IRS proposal (zero basis): ${proposed:,}   correct: ${correct:,}")
        print(f"Interest on ${correct} from {RETURN_DUE} to {PAY_BY}: ${owed_interest}")
        print(f"Respond by {case.due:%a %d %b %Y}; case state: {case.state}")
    return out


if __name__ == "__main__":
    run()
