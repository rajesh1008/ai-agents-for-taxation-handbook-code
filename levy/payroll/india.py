"""India salary TDS (new regime) and provident fund, for an employee in Pune.

Sources (checked 15 Nov 2026 IST):
- New-regime slabs, unchanged for FY 2025-26 and tax year 2026-27: nil to 4 lakh,
  5% 4-8, 10% 8-12, 15% 12-16, 20% 16-20, 25% 20-24, 30% above 24 lakh; standard
  deduction Rs 75,000 for salaried employees; rebate up to Rs 60,000 when total
  income does not exceed Rs 12 lakh, with marginal relief just above (PIB, Budget
  2025; Budget 2026 kept them). Health and education cess 4%.
- From 1 April 2026 salary TDS falls under section 392 of the Income-tax Act, 2025
  (section 192 of the 1961 Act before), and the annual certificate is Form 130
  (formerly Form 16).
- EPF: employee 12% of PF wages; employer 12%, of which 8.33% goes to the pension
  scheme (EPS) on wages capped at Rs 15,000 a month (max Rs 1,250) and the rest to
  EPF. Many employers cap PF wages at Rs 15,000; this one does not (an option).
Amounts are rounded to the rupee. Surcharge (income above Rs 50 lakh) is out of scope.
"""
from decimal import Decimal, ROUND_HALF_UP

from levy.core.money import D, ZERO

SLABS = [(0, "0"), (400000, "0.05"), (800000, "0.10"), (1200000, "0.15"),
         (1600000, "0.20"), (2000000, "0.25"), (2400000, "0.30")]
STD_DEDUCTION = D(75000)
REBATE_LIMIT, REBATE_MAX = D(1200000), D(60000)
CESS = D("0.04")
PF_RATE, EPS_RATE, EPS_WAGE_CAP = D("0.12"), D("0.0833"), D(15000)


class OutOfScope(Exception):
    pass


def rupees(x) -> Decimal:
    return D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def slab_tax(income) -> Decimal:
    income = D(income)
    tax = ZERO
    for i, (lo, rate) in enumerate(SLABS):
        hi = D(SLABS[i + 1][0]) if i + 1 < len(SLABS) else None
        if income > lo:
            top = income if hi is None else min(income, hi)
            tax += (top - lo) * D(rate)
    return tax


def annual_tax(gross_salary, other_deductions=ZERO) -> dict:
    """Tax on salary under the new regime, with rebate, marginal relief and cess."""
    total_income = max(ZERO, D(gross_salary) - STD_DEDUCTION - D(other_deductions))
    if total_income > D(5000000):
        raise OutOfScope("surcharge applies above Rs 50 lakh")
    base = slab_tax(total_income)
    rebate = ZERO
    if total_income <= REBATE_LIMIT:
        rebate = min(base, REBATE_MAX)
    elif base > total_income - REBATE_LIMIT:          # marginal relief
        rebate = base - (total_income - REBATE_LIMIT)
    after = base - rebate
    cess = after * CESS
    return {"total_income": rupees(total_income), "slab_tax": rupees(base),
            "rebate_or_relief": rupees(rebate), "cess": rupees(cess),
            "tax": rupees(after + cess)}


def monthly_tds(annual_gross, months_left: int = 12, tds_so_far=ZERO) -> Decimal:
    """Spread the projected annual tax over the remaining months (the usual method)."""
    due = annual_tax(annual_gross)["tax"] - D(tds_so_far)
    return rupees(max(ZERO, due) / months_left)


def pf(monthly_basic) -> dict:
    w = D(monthly_basic)
    employee = rupees(w * PF_RATE)
    eps = rupees(min(w, EPS_WAGE_CAP) * EPS_RATE)
    employer_total = rupees(w * PF_RATE)
    return {"employee_epf": employee, "employer_eps": eps,
            "employer_epf": employer_total - eps, "employer_total": employer_total}
