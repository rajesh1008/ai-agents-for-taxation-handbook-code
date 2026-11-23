"""Lab 8, part 4: Northbridge India Pvt Ltd (Pune) monthly payroll for one engineer,
tax year 2026-27, new regime, and the marginal-relief case.

Run from code/:  python -m chapters.ch08_ar_ap_payroll.india_payroll
"""
from levy.payroll.india import annual_tax, monthly_tds, pf


def run(verbose=True):
    gross_annual = 1800000           # Rs 18 lakh: basic 60,000 a month + allowances
    t = annual_tax(gross_annual)
    p = pf(60000)
    tds = monthly_tds(gross_annual)
    month_gross = gross_annual // 12
    net = month_gross - tds - p["employee_epf"] - 200      # Rs 200 Maharashtra professional tax
    edge = annual_tax(1285000)       # total income 12,10,000 after standard deduction
    if verbose:
        print("Annual tax, Rs 18 lakh salary:", t)
        print("Monthly TDS:", tds, " PF:", p)
        print(f"Monthly gross {month_gross}, net pay {net}")
        print("Marginal relief case (salary 12,85,000):", edge)
    return t, p, tds, net, edge


if __name__ == "__main__":
    run()
