"""Casa Reyes Taqueria LLC: 2025 Schedule C, SE tax, the home office question and retirement.

Synthetic. Annual totals from the reconciled 2025 books (January to September from the former
bookkeeper's reconciled file, October to December after the Chapter 7 cleanup). Receipts are net
of Indiana sales tax; the $15,000 owner contribution of 14 November is excluded; the three
household charges are owner draws, not expenses.

Run from code/:  python -m chapters.ch10_business_returns.casa_reyes_2025
"""
from levy.core.money import D
from levy.entities.selfemp import (ScheduleC, home_office_simplified, se_tax, sep_max,
                                   solo_401k_max)

EXPENSES = {
    "8 advertising": D("4600"),
    "10 commissions and fees (card processing)": D("18160"),
    "13 depreciation (Form 4562)": D("11240"),
    "15 insurance": D("8900"),
    "16b interest (equipment loan)": D("2310"),
    "17 legal and professional": D("3900"),
    "18 office expense (software)": D("2028"),
    "20b rent (premises)": D("62400"),
    "21 repairs and maintenance": D("9850"),
    "22 supplies": D("12400"),
    "23 taxes and licences (employer payroll taxes)": D("21340"),
    "25 utilities": D("21700"),
    "26 wages": D("229600"),
    "27a other (bank fees, linen, waste)": D("6180"),
}


def schedule_c() -> ScheduleC:
    return ScheduleC("Casa Reyes Taqueria LLC", D("698400"), D("216500"), dict(EXPENSES))


def run(verbose=True):
    c = schedule_c()
    se, half = se_tax(c.net_profit)
    res = {"gross_profit": c.gross_profit, "expenses": c.total_expenses,
           "net_profit": c.net_profit, "se_tax": se, "half_se": half,
           "home_office_if_allowed": home_office_simplified(180, c.tentative_profit),
           "sep_max": sep_max(c.net_profit), "solo_401k_max": solo_401k_max(c.net_profit, age=41)}
    if verbose:
        print(f"Schedule C {c.business}")
        print(f"  1  gross receipts           {c.gross_receipts:>10,}")
        print(f"  4  cost of goods sold       {c.cogs:>10,}")
        print(f"  5  gross profit             {c.gross_profit:>10,}")
        for k, v in c.expenses.items():
            print(f"  {k:<44} {v:>9,}")
        print(f"  28 total expenses           {c.total_expenses:>10,}")
        print(f"  31 net profit               {c.net_profit:>10,}")
        print(f"Schedule SE: net earnings {c.net_profit * D('0.9235'):,.2f}; tax {se:,}; half {half:,}")
        print(f"Home office (simplified, 180 sq ft) IF it qualified: {res['home_office_if_allowed']}")
        print(f"Owner's limits: SEP {res['sep_max']:,}; solo 401(k) {res['solo_401k_max']:,}")
        print("  Casa Reyes has eligible employees: a SEP must give them the same percentage of pay,")
        print("  and a solo 401(k) (owner-only plan) is not available. Ask before advising.")
    return res


if __name__ == "__main__":
    run()
