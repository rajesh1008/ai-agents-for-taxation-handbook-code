"""Tomás Reyes's CP14 (synthetic): an extension payment applied to the wrong year.

On 15 April 2026 Tomás paid $6,000 with his extension through IRS Direct Pay but selected
'estimated tax, 2026' instead of 'extension, 2025'. His 2025 return (filed 13 October 2026,
within the extension) showed $6,000 due; the IRS billed it. Run from code/:
    python -m chapters.ch13_calendar_notices.tomas_cp14
"""
from datetime import date

from levy.core.money import D
from levy.calendar.notices import NoticeCase
from levy.calendar.penalties import failure_to_pay, interest

NOTICE_DATE = date(2026, 11, 9)
BILLED_TO = date(2026, 11, 30)      # the CP14 "pay by" date: 21 days after the notice date
DUE = date(2026, 4, 15)
BALANCE = D(6000)


def run(verbose=True):
    case = NoticeCase("Tomás Reyes", "CP14", NOTICE_DATE)
    ftp = failure_to_pay(BALANCE, DUE, BILLED_TO)
    intr = interest(BALANCE, DUE, BILLED_TO)
    case.move("verified", "agent", "payment found on 2026 account, dated 15 Apr 2026")
    case.move("triaged", "agent", "misapplied payment: request transfer, do not pay")
    case.move("disagree", "Owen Pryce", "ask IRS to move $6,000 to 2025 as of 15 Apr 2026")
    out = {"billed_tax": BALANCE, "ftp": ftp, "interest": intr, "total_billed":
           BALANCE + ftp + intr, "after_transfer": D(0), "due": case.due,
           "state": case.state}
    if verbose:
        print(f"CP14 dated {NOTICE_DATE}: tax {BALANCE:,} + FTP {ftp} + interest {intr} "
              f"= {out['total_billed']:,}")
        print(f"Window ends {case.due:%a %d %b %Y}; after the transfer the balance is 0.")
    return out


if __name__ == "__main__":
    run()
