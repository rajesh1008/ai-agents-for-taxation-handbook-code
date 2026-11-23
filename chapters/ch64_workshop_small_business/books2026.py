"""Lakeview Bakery's 2026 books, return and owner's return (synthetic).

Monthly summaries generated the same way as Chapter 6's 2025 journal
(sales 4% higher, wages 3% higher), opening from the 2025 closing
balances after Chapter 6's suspense reclass, plus the 2026 one-off items
from Chapter 24's bank feed with the answers Maya gave in January 2027
(illustrative). Sales tax is now remitted on the 20th of the following
month, as Indiana's ST-103 schedule allows for Lakeview's filing
frequency, so December's tax is a liability at year end.

Maya joined the group health plan on 1 January 2026; her premium
($612 a month) is in 6030. Gusto did not add it to her W-2 box 1.

Run: python3 -m chapters.ch64_workshop_small_business.books2026
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path

from levy.core.money import D, ZERO, whole_dollars
from levy.ledger.model import Account, AccountType, JournalEntry, Ledger, Line
from levy.ledger.statements import profit_and_loss, balance_sheet
from levy.ledger.taxmap import load_mappings, tax_lines, gaps
from levy.ledger.booktax import meals_disallowance
from levy.entities import qbi
from levy.entities.k1 import s_corp_stock_basis
from levy.rules.packs.us_federal import YEARS, regular_tax
import csv

HERE = Path(__file__).parent
CH6 = HERE.parent / "ch06_books"
FY0, FY1 = date(2026, 1, 1), date(2026, 12, 31)
SEASON = [0.78, 0.80, 0.92, 0.98, 1.02, 0.96, 0.94, 0.95, 0.99, 1.06, 1.22,
          1.38]
OPENING = [("1000", "26025.00", ""), ("1010", "8000.00", ""),
           ("1500", "135300.00", ""), ("1510", "", "56731.00"),
           ("2000", "", "6492.47"), ("2100", "", "5875.00"),
           ("2200", "", "4210.00"), ("2500", "", "1420.00"),
           ("3000", "", "1000.00"), ("3100", "", "93596.53")]
OPENING_BASIS_2026 = D("40399")       # Chapter 10: closing 2025 stock basis
MAYA_HEALTH = D(612)                  # per month, from January 2026
OFFICER = D(6000)                     # per month
MACRS_OLD_2026 = D(9610)              # older assets; illustrative schedule
NEW_ASSETS = [("Second deck oven", date(2026, 3, 9), D("21850.00")),
              ("Hobart mixer", date(2026, 8, 12), D("4815.00"))]
# Maya's answers on Chapter 24's 42 ASK lines (illustrative split by receipt)
ASK_RESOLVED = [
    ("IRS estimates paid for Maya (2 lines)", "3200", D("4800.00")),
    ("Hobart mixer: an asset", "1500", D("4815.00")),
    ("State Farm: Maya's home policy", "3200", D("1290.00")),
    ("Sysco: a year's prepayment for a holiday discount", "1300",
     D("14980.00")),
    ("Venmo to Maya: reimbursed supplies", "5000", D("2367.54")),
    ("Costco: ingredients", "5000", D("1737.27")),
    ("Amazon: packaging", "5010", D("1640.00")),
    ("Amazon: personal", "3200", D("853.38")),
    ("Target: personal", "3200", D("813.48")),
    ("Home Depot: repairs", "6120", D("1220.00")),
    ("Home Depot: personal", "3200", D("612.79")),
]


def coa(led):
    with open(CH6 / "coa.csv") as f:
        for r in csv.DictReader(f):
            led.add_account(Account(r["code"], r["name"],
                                    AccountType(r["type"]),
                                    r["parent"] or None))
    led.add_account(Account("6145", "Bank charges", AccountType("expense"),
                            None))
    led.add_account(Account("1300", "Prepaid supplier deposits",
                            AccountType("asset"), None))
    led.add_account(Account("3010", "Additional paid-in capital",
                            AccountType("equity"), None))


def journal(faults=()):
    """Yield (id, date, memo, lines, source). `faults` lets Experiment 2
    change one thing at a time."""
    n = [0]

    def je(d, memo, lines, src):
        n[0] += 1
        return (f"J26-{n[0]:04d}", d, memo, lines, src)

    yield je(date(2025, 12, 31), "Opening balances 2026", OPENING, "opening")
    prev_stax = 0
    for m, s in enumerate(SEASON, start=1):
        d = date(2026, m, 28)
        shop, online = round(64500 * 1.04 * s), round(14500 * 1.04 * s)
        whole = round(9800 * 1.04 * s)
        refunds = round((shop + online) * 0.006)
        gross = shop + online + whole
        fees = round((shop + online) * 0.029)
        stax = round((shop + online) * 0.07 * 0.55)
        sales_cr = "2100" if "F_STAX_REVENUE" not in faults else "4000"
        yield je(d, f"Sales {d:%Y-%m}", [
            ("1050", f"{gross - refunds + stax}.00", ""),
            ("4000", "", f"{shop}.00"), ("4010", "", f"{online}.00"),
            ("4020", "", f"{whole}.00"), ("4090", f"{refunds}.00", ""),
            (sales_cr, "", f"{stax}.00")], "square+shopify")
        yield je(d, f"Card settlements {d:%Y-%m}", [
            ("1000", f"{gross - refunds + stax - fees}.00", ""),
            ("6140", f"{fees}.00", ""),
            ("1050", "", f"{gross - refunds + stax}.00")], "bank")
        if prev_stax:
            yield je(date(2026, m, 20), f"Remit ST-103 for month {m - 1}", [
                ("2100", f"{prev_stax}.00", ""),
                ("1000", "", f"{prev_stax}.00")], "bank")
        prev_stax = stax
        ingr, pack = round(gross * 0.27), round(gross * 0.035)
        ship = round(online * 0.11)
        yield je(d, f"Suppliers {d:%Y-%m}", [
            ("5000", f"{ingr}.00", ""), ("5010", f"{pack}.00", ""),
            ("5020", f"{ship}.00", ""),
            ("1000", "", f"{ingr + pack + ship}.00")], "bank")
        wages = round(24800 * 1.03 * (0.9 + 0.1 * s))
        officer = int(OFFICER)
        off_acct = "6000" if "F_DIST_AS_WAGES" not in faults else "6000"
        ptax = round((wages + officer) * 0.0765) + 95
        withheld = round((wages + officer) * 0.0765) + round(
            (wages + officer) * 0.09)
        if "F_DEC_DEPOSIT" in faults and m == 12:
            dep = 0
        else:
            dep = withheld + ptax
        yield je(d, f"Payroll {d:%Y-%m} (Gusto)", [
            (off_acct, f"{officer}.00", ""), ("6010", f"{wages}.00", ""),
            ("6020", f"{ptax}.00", ""),
            ("2200", "", f"{withheld + ptax}.00"),
            ("1010", "", f"{wages + officer - withheld}.00")], "gusto")
        if dep:
            yield je(d, f"Federal and state tax deposits {d:%Y-%m}", [
                ("2200", f"{dep}.00", ""), ("1010", "", f"{dep}.00")],
                "gusto")
        yield je(d, f"Fund payroll account {d:%Y-%m}", [
            ("1010", f"{wages + officer - withheld + dep}.00", ""),
            ("1000", "", f"{wages + officer - withheld + dep}.00")], "bank")
        health = 3850 + int(MAYA_HEALTH)
        fixed = [("6100", 7600), ("6110", round(2150 * (0.85 + 0.15 * s))),
                 ("6030", health),
                 ("6040", round((wages + officer) * 0.03)), ("6160", 980),
                 ("6210", 430), ("6145", 25), ("6120", 340),
                 ("6130", 1200 if m in (2, 5, 11, 12) else 450)]
        interest = 9 if m == 1 else (112 if m >= 4 else 0)
        principal = 1420 if m == 1 else (300 if m >= 4 else 0)
        lines = [(a, f"{v}.00", "") for a, v in fixed]
        if interest:
            lines.append(("6180", f"{interest}.00", ""))
        if principal:
            lines.append(("2500", f"{principal}.00", ""))
        total = sum(v for _, v in fixed) + interest + principal
        lines.append(("1000", "", f"{total}.00"))
        yield je(d, f"Overheads and loan {d:%Y-%m}", lines, "bank")
        if m in (3, 6, 9, 12):
            yield je(d, f"Distribution to Maya Torres Q{m // 3}", [
                ("3200", "9000.00", ""), ("1000", "", "9000.00")], "bank")
    # one-off items from the bank feed (Chapter 24)
    loan_acct = "2500" if "F_LOAN_AS_INCOME" not in faults else "4020"
    yield je(date(2026, 3, 6), "Equipment finance advance, First Merchants", [
        ("1000", "18000.00", ""), (loan_acct, "", "18000.00")], "bank")
    oven_acct = "1500" if "F_OVEN_EXPENSED" not in faults else "6120"
    yield je(date(2026, 3, 9), "Second deck oven, placed in service March", [
        (oven_acct, "21850.00", ""), ("1000", "", "21850.00")], "bank")
    if "F_CATERING_OFFBOOKS" not in faults:
        yield je(date(2026, 10, 26), "Wedding catering INV-2026-118 (check)", [
            ("1000", "21400.00", ""), ("4020", "", "21400.00")], "bank")
    yield je(date(2026, 5, 4), "Hamilton County food establishment permit", [
        ("6170", "175.00", ""), ("1000", "", "175.00")], "bank")
    yield je(date(2026, 11, 3), "Donation to food bank", [
        ("6200", "250.00", ""), ("1000", "", "250.00")], "bank")
    yield je(date(2026, 7, 30), "Client and supplier lunches", [
        ("6150", "1940.00", ""), ("2000", "", "1940.00")], "card")
    ask = list(ASK_RESOLVED)
    if "F_PREPAID_EXPENSED" in faults:
        ask = [(w, "5000" if a == "1300" else a, v) for w, a, v in ask]
    if "F_PERSONAL_IN_COGS" in faults:
        ask = [(w, "5000" if a == "3200" else a, v) for w, a, v in ask]
    yield je(date(2026, 12, 31), "Resolve 42 ASK lines per M. Torres", [
        *[(a, f"{v}", "") for _, a, v in ask],
        ("1000", "", f"{sum(v for _, _, v in ask)}")], "adjusting")
    if "F_PREPAID_EXPENSED" not in faults:
        yield je(date(2026, 12, 31), "Sysco prepayment drawn by deliveries",
                 [("5000", f"{SYSCO_DRAWN}", ""),
                  ("1300", "", f"{SYSCO_DRAWN}")], "adjusting")
    yield je(date(2026, 12, 31), "Pay down credit card", [
        ("2000", "6492.47", ""), ("1000", "", "6492.47")], "bank")
    yield je(date(2026, 12, 31), "Interest on savings sweep", [
        ("1000", "334.00", ""), ("4900", "", "334.00")], "bank")
    book_dep = round((D("135300") + D("26665")) / 7)
    yield je(date(2026, 12, 31), "Book depreciation 2026 (SL, 7 yrs)", [
        ("6190", f"{book_dep}.00", ""), ("1510", "", f"{book_dep}.00")],
        "adjusting")


STALE_STAX = D("5875.00")
SYSCO_DRAWN = D("4120.00")   # Sysco statement, deliveries to 31 Dec



def fix_entries():
    """Adjusting entries from the year-end findings (section 64.3)."""
    return [("J26-ADJ1", date(2026, 12, 31),
             "Dec 2024 ST-103 paid by M. Torres personally, Jan 2025",
             [("2100", "5875.00", ""), ("3010", "", "5875.00")],
             "adjusting")]


def ledger(faults=(), fixes=False):
    led = Ledger()
    coa(led)
    extra = fix_entries() if fixes else []
    for jid, d, memo, lines, src in list(journal(faults)) + extra:
        led.post(JournalEntry(jid, d, memo,
                              [Line(a, dr or "0", cr or "0")
                               for a, dr, cr in lines], source=src))
    return led


def maps():
    m = load_mappings(CH6 / "mapping.csv")
    from levy.ledger.taxmap import Mapping
    m["6195"] = replace(m["6195"], approved_by="R. Kulkarni",
                        approved_on=date(2026, 7, 13))
    m.pop("6999", None)
    m["6145"] = replace(m["6210"], account="6145",
                        approved_by="R. Kulkarni",
                        approved_on=date(2027, 1, 12))
    m["1300"] = replace(m["1000"], account="1300",
                        approved_by="R. Kulkarni",
                        approved_on=date(2027, 1, 12))
    m["3010"] = replace(m["3000"], account="3010",
                        approved_by="R. Kulkarni",
                        approved_on=date(2027, 1, 12))
    return m


def section_179(led, faults=()):
    if "F_179_PAGE1" in faults:
        return ZERO
    return sum((c for _, _, c in NEW_ASSETS), D(0)) if \
        "F_OVEN_EXPENSED" not in faults else D("4815.00")


def return_1120s(led, faults=(), fixes=False):
    mp = maps()
    meals = led.balance("6150", FY0, FY1)
    s179 = section_179(led, faults)
    tax_dep = MACRS_OLD_2026 + (sum((c for _, _, c in NEW_ASSETS), D(0))
                                if "F_179_PAGE1" in faults else ZERO)
    adj = {"14": tax_dep - led.balance("6190", FY0, FY1),
           "K11": s179,
           "20": -meals_disallowance(meals),
           "K16c": meals_disallowance(meals)}
    if "F_MEALS_FULL" in faults:
        adj["20"], adj["K16c"] = ZERO, ZERO
    lines = tax_lines(led, mp, FY0, FY1, adj)
    k = {"1 ordinary": lines["22"], "4 interest": lines.get("K4", ZERO),
         "11 sec 179": lines.get("K11", ZERO),
         "12a charity": lines.get("K12a", ZERO),
         "16c nondeductible": lines.get("K16c", ZERO),
         "16d distributions": -led.balance("3200", FY0, FY1)}
    if fixes:
        # Notice 2008-1: the premiums are compensation to the officer
        lines["7"] += MAYA_HEALTH * 12
        lines["18"] -= MAYA_HEALTH * 12
    return lines, k


def maya_w2(led, corrected=False):
    salary = OFFICER * 12
    box1 = salary - (salary * D("0.03"))
    if corrected:
        box1 += MAYA_HEALTH * 12
    return {"box1": box1, "box3": salary, "box5": salary,
            "health_premiums": MAYA_HEALTH * 12}


def maya_1040(k, w2, sehi=ZERO, year=2026, opening_basis=None):
    yp = YEARS[year]
    sch_e = k["1 ordinary"] - k["11 sec 179"]
    agi = w2["box1"] + k["4 interest"] + sch_e - sehi
    std = yp["std"].value["single"]
    before_qbi = max(ZERO, agi - std)
    # Reg. 1.199A-3(b)(1)(vi): the self-employed health insurance
    # deduction attributable to the trade reduces QBI
    q = qbi.deduction(sch_e - sehi, before_qbi, joint=False, year=year)
    ti = max(ZERO, before_qbi - q)
    tax = regular_tax(ti, yp["brackets"].value["single"],
                      yp["table_limit"].value)
    return {"wages": w2["box1"], "Sch E nonpassive": sch_e,
            "QBI": sch_e - sehi,
            "SE health deduction": sehi, "AGI": agi,
            "standard deduction": std, "QBI deduction": q,
            "taxable income": ti, "tax": tax}


def run(verbose=True, faults=(), fixes=True):
    led = ledger(faults, fixes)
    pl = profit_and_loss(led, FY0, FY1)
    lines, k = return_1120s(led, faults, fixes)
    contrib = STALE_STAX if fixes else ZERO
    basis = s_corp_stock_basis(OPENING_BASIS_2026 + contrib, k)
    out = {"tb_ties": led.tb_ties(FY1), "net_income": pl["net_income"],
           "lines": lines, "k": k, "basis": basis, "contribution": contrib,
           "maya_as_drafted": maya_1040(k, maya_w2(led)),
           "maya_corrected": maya_1040(k, maya_w2(led, True),
                                       sehi=MAYA_HEALTH * 12),
           "balances": {a: led.balance(a, None, FY1)
                        for a in ("1000", "2100", "2200", "2500", "3200")},
           "gaps": gaps(led, maps(), FY0, FY1)}
    if verbose:
        print("TB ties:", out["tb_ties"], " book net income",
              pl["net_income"])
        for kk, v in lines.items():
            print(f"  {kk:>5} {v:>12,}")
        print("K:", {a: str(b) for a, b in k.items()})
        print("basis closing", basis.closing, "gain", basis.gain_on_distribution)
        print("balances", {a: str(b) for a, b in out["balances"].items()})
        print("Maya as drafted", out["maya_as_drafted"])
        print("Maya corrected", out["maya_corrected"])
        print("gaps", out["gaps"])
    return out, led


if __name__ == "__main__":
    run()
