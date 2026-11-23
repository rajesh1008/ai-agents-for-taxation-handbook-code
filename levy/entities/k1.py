"""Schedule K-1 allocation and owner basis.

S corporations allocate every Schedule K item per share, per day (IRC 1377(a)); partnerships
allocate under the partnership agreement (IRC 704(a)), after guaranteed payments (707(c)),
which are ordinary income to the partner and subject to SE tax. S corporation stock basis is
adjusted in the order of Reg. 1.1367-1(f): increases for income, then decreases for
distributions, then nondeductible expenses, then losses and deductions. Distributions above
basis are capital gain; losses above basis (stock and debt) are suspended.
"""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Dict, List, Tuple

from ..core.money import D, ZERO, whole_dollars

INCOME_ITEMS = {"1 ordinary", "4 interest", "5a dividends", "7 net STCG", "8a net LTCG"}
DEDUCTION_ITEMS = {"11 sec 179", "12a charity"}
NONDEDUCTIBLE = "16c nondeductible"
DISTRIBUTIONS = "16d distributions"


@dataclass
class Holding:
    owner: str
    shares: int
    start: date
    end: date

    def share_days(self) -> int:
        return self.shares * ((self.end - self.start).days + 1)


def per_share_per_day(items: Dict[str, Decimal], holdings: List[Holding]) -> Dict[str, Dict[str, Decimal]]:
    """Allocate each item by share-days per owner; rounding remainder goes to the largest owner
    so every item still totals to the entity's Schedule K."""
    total = D(sum(h.share_days() for h in holdings))
    days: Dict[str, int] = {}
    for h in holdings:
        days[h.owner] = days.get(h.owner, 0) + h.share_days()
    largest = max(days, key=days.get)
    out: Dict[str, Dict[str, Decimal]] = {o: {} for o in days}
    for item, amt in items.items():
        if item == DISTRIBUTIONS:
            continue                          # distributions are actual, not allocated
        for o, d in days.items():
            out[o][item] = whole_dollars(amt * D(d) / total)
        out[largest][item] += amt - sum(out[o][item] for o in days)
    return out


def partnership(ordinary_before_gp: Decimal, guaranteed: Dict[str, Decimal],
                shares: Dict[str, Decimal]) -> Dict[str, Dict[str, Decimal]]:
    """Ordinary income after guaranteed payments, split by profit shares (must sum to 1)."""
    if sum(shares.values()) != 1:
        raise ValueError("profit shares must sum to 100%")
    remaining = ordinary_before_gp - sum(guaranteed.values(), ZERO)
    out = {}
    for p, s in shares.items():
        gp = guaranteed.get(p, ZERO)
        share = whole_dollars(remaining * s)
        out[p] = {"1 ordinary": share, "4c guaranteed payments": gp,
                  "14a SE earnings": share + gp}
    return out


@dataclass
class BasisResult:
    opening: Decimal
    after_income: Decimal
    after_distributions: Decimal
    after_nondeductible: Decimal
    closing: Decimal
    gain_on_distribution: Decimal
    suspended_losses: Decimal
    steps: List[Tuple[str, Decimal]] = field(default_factory=list)


def s_corp_stock_basis(opening: Decimal, k1: Dict[str, Decimal], loss_items=()) -> BasisResult:
    steps = [("opening", opening)]
    inc = sum((v for k, v in k1.items() if k in INCOME_ITEMS and v > 0), ZERO)
    b = opening + inc
    steps.append(("+ income items", inc))
    a1 = b
    dist = k1.get(DISTRIBUTIONS, ZERO)
    gain = max(ZERO, dist - b)
    b = max(ZERO, b - dist)
    steps.append(("- distributions", dist))
    a2 = b
    nd = min(b, k1.get(NONDEDUCTIBLE, ZERO))
    b -= nd
    steps.append(("- nondeductible expenses", nd))
    a3 = b
    losses = sum((k1.get(k, ZERO) for k in DEDUCTION_ITEMS), ZERO) + \
        sum((-v for k, v in k1.items() if k in INCOME_ITEMS and v < 0), ZERO) + \
        sum(loss_items, ZERO)
    allowed = min(b, losses)
    b -= allowed
    steps.append(("- losses and deductions", allowed))
    return BasisResult(opening, a1, a2, a3, b, gain, losses - allowed, steps)
