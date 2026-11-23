"""Accounts receivable / payable ageing. The same code serves both sides."""
from dataclasses import dataclass
from datetime import date

from levy.core.money import D, ZERO

BUCKETS = [("current", 0), ("1-30", 30), ("31-60", 60), ("61-90", 90), ("over 90", None)]


@dataclass(frozen=True)
class OpenItem:
    party: str
    number: str
    issued: date
    due: date
    amount: object        # original amount
    paid: object = 0      # applied payments and credits

    @property
    def open(self):
        return D(self.amount) - D(self.paid)


def bucket(item: OpenItem, as_of: date) -> str:
    late = (as_of - item.due).days
    if late <= 0:
        return "current"
    for name, limit in BUCKETS[1:]:
        if limit is None or late <= limit:
            return name
    return "over 90"


def ageing(items, as_of: date) -> dict:
    """{party: {bucket: amount}} plus a 'TOTAL' row. Fully paid items drop out."""
    rep = {}
    for it in items:
        if it.open == ZERO:
            continue
        row = rep.setdefault(it.party, {b: ZERO for b, _ in BUCKETS})
        row[bucket(it, as_of)] += it.open
    rep["TOTAL"] = {b: sum((r[b] for p, r in rep.items()), ZERO) for b, _ in BUCKETS}
    return rep


def dso(receivables_end, credit_sales, days: int = 365):
    """Days sales outstanding: receivables / credit sales x days."""
    return (D(receivables_end) / D(credit_sales) * days).quantize(D("0.1"))
