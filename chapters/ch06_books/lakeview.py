"""Chapter 6 lab: Lakeview Bakery's 2025 books, statements, tax lines and M-1.

Run from code/:  python -m chapters.ch06_books.lakeview
"""
import csv
from collections import defaultdict
from datetime import date
from pathlib import Path

from levy.core.money import D, ZERO
from levy.ledger.booktax import M1, Difference, meals_disallowance
from levy.ledger.model import Account, AccountType, JournalEntry, Ledger, Line
from levy.ledger.statements import balance_sheet, cash_flow_indirect, profit_and_loss
from levy.ledger.taxmap import F1120S_LINES, gaps, load_mappings, tax_lines

HERE = Path(__file__).parent
FY0, FY1 = date(2025, 1, 1), date(2025, 12, 31)
TAX_DEPRECIATION = D("51804")     # 12,904 MACRS on older assets + 38,900 section 179 (oven)
MACRS = D("12904")                # page 1, line 14
SECTION_179 = D("38900")          # S corp: separately stated, Schedule K line 11 (not page 1)


def load_ledger() -> Ledger:
    led = Ledger()
    with open(HERE / "coa.csv") as f:
        for r in csv.DictReader(f):
            led.add_account(Account(r["code"], r["name"], AccountType(r["type"]), r["parent"] or None))
    grouped = defaultdict(list)
    meta = {}
    with open(HERE / "lakeview_2025_journal.csv") as f:
        for r in csv.DictReader(f):
            grouped[r["id"]].append(Line(r["account"], r["debit"] or "0", r["credit"] or "0"))
            meta[r["id"]] = r
    for jid, lines in grouped.items():
        r = meta[jid]
        led.post(JournalEntry(jid, date.fromisoformat(r["date"]), r["memo"], lines, source=r["source"]))
    return led


def clear_suspense(led: Ledger) -> None:
    """Maya's answers about the $3,312.47 in Ask My Accountant (13 July 2026)."""
    led.post(JournalEntry("JE-AMA1", date(2025, 12, 31), "Reclass Ask My Accountant per M. Torres",
        [Line("6210", debit="1180.00"), Line("6150", debit="412.47"),
         Line("3200", debit="1720.00"), Line("6999", credit="3312.47")],
        source="adjusting", evidence=("email:maya-2026-07-13",)))


def m1_for(led: Ledger) -> M1:
    pl = profit_and_loss(led, FY0, FY1)
    meals = led.balance("6150", FY0, FY1)
    book_dep = led.balance("6190", FY0, FY1)
    return M1(pl["net_income"], [
        # expenses on books not on Schedule K
        Difference("Meals, 50% not deductible", meals_disallowance(meals), "permanent", "3b",
                   "IRC 274(n)"),
        Difference("Penalty, not deductible", led.balance("6195", FY0, FY1), "permanent", "3other",
                   "IRC 162(f)"),
        Difference("Book depreciation", book_dep, "temporary", "3a", "Form 4562"),
        # deductions on Schedule K not charged against book income
        Difference("Tax depreciation (MACRS + section 179)", TAX_DEPRECIATION, "temporary", "6a",
                   "IRC 168, 179"),
    ])


def main():
    led = load_ledger()
    print("Trial balance ties:", led.tb_ties(FY1))
    pl = profit_and_loss(led, FY0, FY1)
    print(f"Income {pl['total_income']:,}  Expenses {pl['total_expenses']:,}  Net {pl['net_income']:,}")
    bs = balance_sheet(led, FY1, FY0)
    print(f"Assets {bs['total_assets']:,} = Liab {bs['total_liabilities']:,} + Equity {bs['total_equity']:,}: {bs['balances']}")
    cf = cash_flow_indirect(led, FY0, FY1, cash={"1000", "1010", "1050"},
                            investing={"1500"}, financing={"2500", "3000", "3200"})
    print({k: (f"{v:,}" if not isinstance(v, bool) else v) for k, v in cf.items()})
    maps = load_mappings(HERE / "mapping.csv")
    print("Gaps before review:")
    for g in gaps(led, maps, FY0, FY1):
        print("  ", g)
    # reviewer decisions
    from dataclasses import replace
    maps["6195"] = replace(maps["6195"], approved_by="R. Kulkarni", approved_on=date(2026, 7, 13))
    clear_suspense(led)
    del maps["6999"]
    led.accounts.pop("6999")  # emptied and retired after the reclass is posted
    print("Gaps after review:", gaps(led, maps, FY0, FY1))
    adj = {"14": MACRS - led.balance("6190", FY0, FY1),
           "K11": SECTION_179,
           "20": -meals_disallowance(led.balance("6150", FY0, FY1)),
           "K16c": meals_disallowance(led.balance("6150", FY0, FY1))}
    lines = tax_lines(led, maps, FY0, FY1, adj)
    for k, v in lines.items():
        print(f"  {k:>5}  {F1120S_LINES.get(k, ''):<45} {v:>12,}")
    m1 = m1_for(led).lines()
    print("Schedule M-1:", {k: f"{v:,}" for k, v in m1.items()})
    # Schedule K line 18 = lines 1-10 less lines 11-12d and 14p; 16c is not in it
    k18 = (lines["22"] + lines.get("K4", ZERO) - lines.get("K11", ZERO)
           - lines.get("K12a", ZERO))
    print("Schedule K line 18 from lines:", f"{k18:,}", " ties to M-1 line 8:", k18 == m1["8"])


if __name__ == "__main__":
    main()
