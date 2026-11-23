"""Three-year cost of owning a tax-AI capability (Chapter 61).

Every input is a named assumption so that a reader can replace it.
Costs are in US dollars. 'Build' means the firm writes and runs the
system; 'buy' means a vendor licence plus the firm's own integration,
evaluation and review; 'configure' means a platform the firm already
licenses, switched on and set up for the firm's own work.
"""
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class Option:
    name: str
    one_off: float            # build or integration, year 0
    fixed_per_year: float     # licence floor, hosting, upkeep staff
    per_return: float         # licence per return plus model usage
    eval_per_year: float      # the firm's own gold-set evaluation
    review_min_saved: float   # reviewer minutes saved per return
    prep_min_saved: float     # preparer minutes saved per return
    exit_cost: float = 0.0    # leaving: data export, re-validation


@dataclass
class Firm:
    returns: List[int]        # returns in each year
    preparer_rate: float
    reviewer_rate: float
    realised: float = 1.0     # share of saved minutes that become value


def cost(o: Option, f: Firm, include_exit: bool = False) -> Dict:
    years = []
    for y, n in enumerate(f.returns):
        spend = o.fixed_per_year + o.per_return * n + o.eval_per_year
        if y == 0:
            spend += o.one_off
        saved = n * f.realised * (o.prep_min_saved * f.preparer_rate
                                  + o.review_min_saved
                                  * f.reviewer_rate) / 60
        years.append({"year": y + 1, "returns": n, "spend": spend,
                      "saved": saved, "net": saved - spend})
    total_spend = sum(x["spend"] for x in years)
    if include_exit:
        total_spend += o.exit_cost
    total_saved = sum(x["saved"] for x in years)
    return {"option": o.name, "years": years, "spend": total_spend,
            "saved": total_saved, "net": total_saved - total_spend}


def breakeven_returns(o: Option, f: Firm, lo: int = 0,
                      hi: int = 200000) -> int:
    """Smallest steady yearly volume at which three years break even,
    or -1 when no volume up to hi does."""
    def net(n):
        g = Firm([n] * len(f.returns), f.preparer_rate, f.reviewer_rate,
                 f.realised)
        return cost(o, g)["net"]
    if net(hi) < 0:
        return -1
    while lo < hi:
        mid = (lo + hi) // 2
        if net(mid) >= 0:
            hi = mid
        else:
            lo = mid + 1
    return lo
