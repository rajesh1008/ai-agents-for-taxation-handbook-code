"""Northbridge's IRS examination (synthetic): Form 1120 for 2023, research credit.

LB&I's IDR process (IRM 4.46.4): the examiner discusses each IDR with the taxpayer and agrees
a response date; a missed date leads to a delinquency notice, then a pre-summons letter, then
a summons. The assessment statute (IRC 6501(a)) runs three years from filing.
Run from code/:  python -m chapters.ch13_calendar_notices.northbridge_idr
"""
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import List

FILED_2023 = date(2024, 10, 10)


def ased(filed: date, years: int = 3) -> date:
    return filed.replace(year=filed.year + years)


@dataclass
class IDR:
    number: int
    issued: date
    agreed_due: date
    items: List[str]
    received: List[str] = field(default_factory=list)

    def status(self, today: date) -> str:
        if set(self.items) <= set(self.received):
            return "complete"
        if today > self.agreed_due:
            return "late: expect a delinquency notice; tell the examiner before the date"
        if (self.agreed_due - today).days <= 10:
            return "due within 10 days"
        return "open"


def run(verbose=True):
    idr = IDR(1, date(2026, 11, 10), date(2026, 12, 10), [
        "Research credit study for 2023 and its workpapers",
        "Payroll registers for the 14 employees whose wages were claimed",
        "Project list with technical uncertainty narrative per project",
        "Contracts for funded research with customers",
        "Form 6765 computation and base-period gross receipts",
    ])
    idr.received += idr.items[:2]
    today = date(2026, 12, 2)
    out = {"ased": ased(FILED_2023), "status": idr.status(today),
           "missing": [i for i in idr.items if i not in idr.received]}
    if verbose:
        print(f"ASED for 2023 Form 1120: {out['ased']}")
        print(f"IDR 1 status on {today}: {out['status']}")
        for m in out["missing"]:
            print("  missing:", m)
    return out


if __name__ == "__main__":
    run()
