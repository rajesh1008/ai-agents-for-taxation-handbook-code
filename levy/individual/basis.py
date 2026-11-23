"""Basis repair before Form 8949: RSU sales and digital assets.

RSU shares: the value at vest is already wages (W-2 box 1). Brokers often report
these sales with basis 0 or 'not reported'. The correct basis is shares x FMV at
vest, and Form 8949 shows the broker's figure with adjustment code B.

Digital assets sold in 2025: Form 1099-DA reports gross proceeds only; basis must
come from the taxpayer's own records. No record, no number: the sale is a gap.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import List, Optional

from ..core.money import D, ZERO, cents
from .facts import Lot1099B, VestRecord, BasisRecord


@dataclass
class Line8949:
    description: str
    acquired: object
    sold: object
    proceeds: Decimal
    basis: Decimal
    code: str               # "" or "B"
    adjustment: Decimal      # column (g)
    long_term: bool
    box: str                 # A/B/C (short) or D/E/F (long); G-L for 1099-DA in 2025 form
    evidence: str

    @property
    def gain(self) -> Decimal:
        return self.proceeds - self.basis + self.adjustment


class BasisGap(Exception):
    pass


def _holding_long(acq, sold) -> bool:
    if acq is None:
        return False
    try:
        one_year = acq.replace(year=acq.year + 1)
    except ValueError:              # 29 Feb
        one_year = acq.replace(year=acq.year + 1, day=28)
    return sold > one_year          # more than one year


def repair(sales: List[Lot1099B], vests: List[VestRecord],
           records: List[BasisRecord]) -> List[Line8949]:
    out = []
    by_vest = {(v.grant, v.vest_date): v for v in vests}
    by_desc = {(r.description, r.acquired): r for r in records}
    for s in sales:
        long_t = _holding_long(s.acquired, s.sold)
        if s.description.startswith("RSU"):
            # description convention: "RSU <grant> <shares> sh"
            _, grant, shares, _ = s.description.split()
            v = by_vest.get((grant, s.acquired))
            if v is None:
                raise BasisGap(f"no vest record for {s.description} acquired {s.acquired}")
            true_basis = cents(D(shares) * v.fmv_per_share)
            rb = s.reported_basis if s.reported_basis is not None else ZERO
            adj = rb - true_basis          # negative: reduces the reported gain
            out.append(Line8949(s.description, s.acquired, s.sold, s.proceeds, rb,
                                "B" if adj else "", adj, long_t,
                                ("D" if long_t else "A") if s.reported_basis is not None else ("E" if long_t else "B"),
                                f"vest {v.vest_date} {shares} sh x {v.fmv_per_share}"))
        elif s.form == "1099-DA":
            r = by_desc.get((s.description, s.acquired))
            if r is None:
                raise BasisGap(f"no basis record for {s.description} acquired {s.acquired}; "
                               "ask the client, do not estimate")
            out.append(Line8949(s.description, s.acquired, s.sold, s.proceeds, r.basis, "", ZERO,
                                long_t, "K" if long_t else "H", r.source))
        else:
            if s.reported_basis is None:
                raise BasisGap(f"basis not reported for {s.description}")
            out.append(Line8949(s.description, s.acquired, s.sold, s.proceeds, s.reported_basis,
                                "", ZERO, long_t, "D" if long_t else "A", s.source))
    return out
