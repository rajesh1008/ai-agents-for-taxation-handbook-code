"""Schedule C, Schedule SE, home office and retirement for the self-employed, TY2025.

Sources (opened 15 Nov 2026 IST): Schedule SE instructions (2025): net earnings = 92.35% of
net profit; 12.4% Social Security up to the wage base ($176,100 for 2025, reduced by W-2 Social
Security wages); 2.9% Medicare; half of SE tax is an adjustment. Pub 587: simplified home
office $5 per square foot, at most 300 sq ft, limited to the business's gross income less other
expenses. Pub 560 (2025): SEP and solo 401(k) limit $70,000; elective deferral $23,500;
self-employed contribution rate 20% of net earnings after the SE-tax deduction when the plan
rate is 25%.
"""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict

from ..core.money import D, ZERO, cents, whole_dollars

SS_WAGE_BASE = {2025: D(176100), 2026: D(184500),
                2027: D(192300)}          # SSA contribution and benefit base, 2027
SE_FACTOR = D("0.9235")
DC_LIMIT = {2025: D(70000), 2026: D(72000)}
DEFERRAL = {2025: D(23500), 2026: D(24500)}


@dataclass
class ScheduleC:
    business: str
    gross_receipts: Decimal
    cogs: Decimal
    expenses: Dict[str, Decimal] = field(default_factory=dict)   # Part II lines
    home_office: Decimal = ZERO                                     # line 30

    @property
    def gross_profit(self) -> Decimal:
        return self.gross_receipts - self.cogs

    @property
    def total_expenses(self) -> Decimal:
        return sum(self.expenses.values(), ZERO)

    @property
    def tentative_profit(self) -> Decimal:            # line 29
        return self.gross_profit - self.total_expenses

    @property
    def net_profit(self) -> Decimal:                  # line 31
        return self.tentative_profit - self.home_office


def home_office_simplified(sq_ft: int, tentative_profit: Decimal) -> Decimal:
    """Pub 587 simplified method: $5 x up to 300 sq ft, not more than the line 29 profit."""
    return max(ZERO, min(D(5) * min(sq_ft, 300), tentative_profit))


def se_tax(net_profit: Decimal, w2_ss_wages: Decimal = ZERO, year: int = 2025):
    """Return (SE tax, deductible half), both rounded to cents. Below $400 of net earnings: 0."""
    ne = cents(net_profit * SE_FACTOR)
    if ne < 400:
        return ZERO, ZERO
    room = max(ZERO, SS_WAGE_BASE[year] - w2_ss_wages)
    ss = cents(min(ne, room) * D("0.124"))
    med = cents(ne * D("0.029"))
    tax = ss + med
    return tax, cents(tax / 2)


def sep_max(net_profit: Decimal, year: int = 2025) -> Decimal:
    """Self-employed SEP limit: 20% of (net profit - half SE tax), capped."""
    _, half = se_tax(net_profit, year=year)
    return min(DC_LIMIT[year], whole_dollars((net_profit - half) * D("0.20")))


def solo_401k_max(net_profit: Decimal, year: int = 2025, age: int = 40) -> Decimal:
    """Elective deferral plus 20% employer contribution, total capped (no catch-up modelled)."""
    if age >= 50:
        raise ValueError("catch-up contributions not modelled")
    _, half = se_tax(net_profit, year=year)
    earned = net_profit - half
    deferral = min(DEFERRAL[year], earned)
    employer = whole_dollars(earned * D("0.20"))
    return min(DC_LIMIT[year], deferral + employer)
