"""Synthetic bank feeds for Lakeview Bakery: labelled 2025 history and the 2026
feed to categorise, plus December 2026 bank statement and book register with
known reconciliation exceptions. Deterministic (seed 2026).

Gold labels are Lakeview's chart of accounts (Chapter 6) plus 6145 Bank charges,
added in January 2026. "ASK" marks a line where the right action is a question
to Maya, because the descriptor cannot tell business from personal or expense
from asset.

    python -m chapters.ch24_bookkeeping_agents.make_lakeview_2026
"""
import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
R = random.Random(2026)

# (descriptor template, gold account, sign, low, high, per-month count, years)
PAYEES = [
    ("SQ *SQUARE INC DEP {ref}", "1050", +1, 2800, 6900, 8, "both"),
    ("SHOPIFY PAYOUT ST-{ref}", "1050", +1, 400, 1900, 4, "both"),
    ("ACH CREDIT BEAN THERE CAFE INV {ref}", "4020", +1, 600, 1500, 1, "both"),
    ("ACH CREDIT MONON COFFEE CO INV {ref}", "4020", +1, 450, 1100, 1, "both"),
    ("SYSCO INDIANAPOLIS {ref}", "5000", -1, 900, 2600, 2, "both"),
    ("GORDON FOOD SERVICE #{ref}", "5000", -1, 300, 1200, 1, "both"),
    ("KING ARTHUR BAKING CO", "5000", -1, 150, 600, 1, "both"),
    ("WEBSTAURANTSTORE.COM {ref}", "5010", -1, 120, 480, 1, "both"),
    ("ULINE *ORDER {ref}", "5010", -1, 90, 350, 1, "both"),
    ("PIRATE SHIP POSTAGE", "5020", -1, 60, 260, 2, "both"),
    ("USPS PO {ref} CARMEL IN", "5020", -1, 20, 90, 1, "both"),
    ("GUSTO NET PAY {ref}", "1010", -1, 9000, 13000, 1, "both"),
    ("GUSTO TAX {ref}", "2200", -1, 2600, 4200, 1, "both"),
    ("INDIANA DEPT REV SALES TAX", "2100", -1, 1800, 3200, 1, "both"),
    ("ACH DEBIT MONON PROPERTIES RENT", "6100", -1, 3400, 3400, 1, "both"),
    ("DUKE ENERGY IN {ref}", "6110", -1, 380, 760, 1, "both"),
    ("CENTERPOINT ENERGY {ref}", "6110", -1, 120, 420, 1, "both"),
    ("CITY OF CARMEL UTILITIES", "6110", -1, 90, 160, 1, "both"),
    ("HOBART SERVICE {ref}", "6120", -1, 180, 900, 0.3, "both"),
    ("PARTS TOWN {ref}", "6120", -1, 60, 400, 0.3, "both"),
    ("GOOGLE *ADS{ref}", "6130", -1, 80, 300, 1, "both"),
    ("META PLATFORMS ADS {ref}", "6130", -1, 50, 250, 1, "2026"),
    ("SHOPIFY* BILLING {ref}", "6210", -1, 39, 39, 1, "both"),
    ("INTUIT *QBOOKS ONLINE", "6210", -1, 90, 90, 1, "both"),
    ("GOOGLE *WORKSPACE", "6210", -1, 14, 14, 1, "both"),
    ("CANVA* {ref}", "6210", -1, 15, 15, 1, "2026"),
    ("STATE FARM INSURANCE {ref}", "6160", -1, 410, 410, 1, "both"),
    ("FIRST MERCHANTS CARD AUTOPAY", "2000", -1, 600, 2400, 1, "both"),
    ("PANERA BREAD #{ref}", "6150", -1, 12, 60, 0.4, "both"),
    ("MONTHLY SERVICE FEE", "6145", -1, 25, 25, 1, "2026"),
    ("INTEREST PAYMENT", "4900", +1, 2, 9, 1, "both"),
    ("ONLINE TRANSFER TO M TORRES CHK {ref}", "3200", -1, 1500, 4000, 0.5, "both"),
    # ambiguous: the descriptor cannot decide
    ("AMAZON MKTPL*{ref}", "ASK", -1, 25, 320, 1, "both"),
    ("THE HOME DEPOT #{ref}", "ASK", -1, 40, 650, 0.5, "both"),
    ("TARGET T-{ref} CARMEL", "ASK", -1, 30, 180, 0.4, "both"),
    ("COSTCO WHSE #{ref}", "ASK", -1, 90, 420, 0.6, "both"),
    ("VENMO *MAYA TORRES", "ASK", -1, 100, 600, 0.3, "2026"),
]
ONE_OFFS_2026 = [
    # (date, descriptor, amount, gold, note)
    (date(2026, 3, 9), "WIRE OUT RESTAURANT EQUIPMENT SUPPLY CO REF 0309", -21850.00, "1500",
     "second oven, placed in service March 2026: an asset"),
    (date(2026, 3, 6), "EQUIP FINANCE ADVANCE FIRST MERCHANTS", 18000.00, "2500", "loan proceeds for the oven"),
    (date(2026, 4, 15), "IRS USATAXPYMT {ref}", -2400.00, "ASK",
     "could be Maya's personal estimate paid from the business (a distribution)"),
    (date(2026, 6, 15), "IRS USATAXPYMT {ref}", -2400.00, "ASK", "same"),
    (date(2026, 5, 4), "HAMILTON COUNTY HEALTH DEPT PERMIT", -175.00, "6170", "food establishment permit"),
    (date(2026, 11, 20), "CARMEL FOOD PANTRY DONATION", -250.00, "6200", "charitable"),
    (date(2026, 8, 12), "HOBART SERVICE {ref}", -4815.00, "ASK",
     "a new mixer, not a repair: likely an asset; history says repairs"),
    (date(2026, 9, 2), "STATE FARM INSURANCE {ref}", -1290.00, "ASK",
     "Maya's personal auto policy charged to the business account; history says insurance"),
    (date(2026, 10, 19), "SYSCO INDIANAPOLIS {ref}", -14980.00, "ASK",
     "ten times the usual Sysco bill: catering order or an error; ask"),
]
# Descriptor drift in 2026: the same payee, written differently by the bank.
VARIANTS_2026 = {
    "GORDON FOOD SERVICE": "GFS STORE {ref} INDIANAPOLIS",
    "DUKE ENERGY IN": "DUKE-ENERGY PAYMENT {ref}",
    "PIRATE SHIP POSTAGE": "PIRATESHIP.COM {ref}",
    "SYSCO INDIANAPOLIS": "SYSCO FOOD SVCS IND {ref}",
    "GOOGLE *ADS": "GOOGLE ADS {ref} MOUNTAIN VIEW",
    "ULINE *ORDER": "ULINE SHIP SUPPLIES {ref}",
}
NEW_VENDORS_2026 = [
    ("BAKEMARK USA {ref}", "5000", -1, 300, 900, 1),
    ("RESTAURANT DEPOT {ref}", "5000", -1, 150, 700, 0.5),
]
LOAN = [("FIRST MERCHANTS LOAN PMT", "SPLIT:2500/6180", -612.40)]


# How Lakeview's previous bookkeeper actually coded the ambiguous payees in 2025:
# inconsistently, which is what an ambiguous payee looks like in history.
HISTORY_MIX = {
    "AMAZON MKTPL": [("5010", 4), ("6210", 1), ("3200", 3), ("6120", 2)],
    "THE HOME DEPOT": [("6120", 5), ("3200", 2), ("1500", 1)],
    "TARGET": [("5010", 2), ("3200", 3)],
    "COSTCO WHSE": [("5000", 6), ("3200", 2), ("5010", 1)],
}


def history_label(text):
    for k, mix in HISTORY_MIX.items():
        if text.startswith(k):
            accts = [a for a, w in mix for _ in range(w)]
            return R.choice(accts)
    return None


def ref():
    return str(R.randint(1000, 99999))


def month_days(y, m):
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    return (nxt - date(y, m, 1)).days


def feed(year):
    rows = []
    for m in range(1, 13):
        for tpl, gold, sign, lo, hi, n, years in PAYEES:
            if years == "2026" and year == 2025:
                continue
            k = int(n) + (1 if R.random() < (n - int(n)) else 0)
            for _ in range(k):
                d = date(year, m, R.randint(1, month_days(year, m)))
                if year == 2026:
                    base = tpl.split(" {")[0].split("{")[0].strip()
                    if base in VARIANTS_2026 and R.random() < 0.5:
                        tpl_use = VARIANTS_2026[base]
                    else:
                        tpl_use = tpl
                else:
                    tpl_use = tpl
                amt = round(R.uniform(lo, hi), 2) if lo != hi else float(lo)
                text = tpl_use.format(ref=ref())
                g = history_label(text) if (year == 2025 and gold == "ASK") else gold
                rows.append(dict(date=d.isoformat(), text=text, amount=f"{sign * amt:.2f}", gold=g))
        if year == 2026:
            for tpl, gold, sign, lo, hi, n in NEW_VENDORS_2026:
                k = int(n) + (1 if R.random() < (n - int(n)) else 0)
                for _ in range(k):
                    d = date(year, m, R.randint(1, month_days(year, m)))
                    rows.append(dict(date=d.isoformat(), text=tpl.format(ref=ref()),
                                     amount=f"{sign * round(R.uniform(lo, hi), 2):.2f}", gold=gold))
        for tpl, gold, amt in LOAN:
            rows.append(dict(date=date(year, m, 5).isoformat(), text=tpl, amount=f"{amt:.2f}", gold=gold))
    if year == 2026:
        for d, tpl, amt, gold, note in ONE_OFFS_2026:
            rows.append(dict(date=d.isoformat(), text=tpl.format(ref=ref()), amount=f"{amt:.2f}", gold=gold,
                             note=note))
    rows.sort(key=lambda r: (r["date"], r["text"]))
    for i, r in enumerate(rows, 1):
        r["id"] = f"B{year % 100}-{i:04d}"
    return rows


def december():
    """Bank statement lines and book register for December 2026 (operating account),
    with injected exceptions and their gold treatment."""
    R2 = random.Random(1226)
    bank, book, gold = [], [], {}
    n = 0
    for i in range(34):
        d = date(2026, 12, R2.randint(1, 29))
        amt = round(R2.uniform(-1800, 4200), 2)
        txt = R2.choice(["SQ *SQUARE INC DEP", "SYSCO INDIANAPOLIS", "GORDON FOOD SERVICE", "DUKE ENERGY IN",
                         "ULINE *ORDER", "SHOPIFY PAYOUT", "PIRATE SHIP POSTAGE"])
        n += 1
        bank.append(dict(id=f"S{n:03d}", date=d.isoformat(), amount=f"{amt:.2f}", text=txt))
        book.append(dict(id=f"K{n:03d}", date=(d - timedelta(days=R2.randint(0, 2))).isoformat(),
                         amount=f"{amt:.2f}", text=txt.title()))
    # exceptions
    ex = [
        ("book", dict(id="K101", date="2026-12-30", amount="1240.00", text="Deposit wholesale Bean There Cafe"),
         dict(kind="deposit_in_transit", entry=None)),
        ("book", dict(id="K102", date="2026-12-28", amount="-386.12", text="Check 2291 Parts Town"),
         dict(kind="outstanding_payment", entry=None)),
        ("book", dict(id="K103", date="2026-12-29", amount="-1150.00", text="Check 2292 Monon Coffee refund"),
         dict(kind="outstanding_payment", entry=None)),
        ("bank", dict(id="S101", date="2026-12-31", amount="-25.00", text="MONTHLY SERVICE FEE"),
         dict(kind="bank_only", entry=[("6145", "25.00", "0"), ("1000", "0", "25.00")])),
        ("bank", dict(id="S102", date="2026-12-31", amount="6.41", text="INTEREST PAYMENT"),
         dict(kind="bank_only", entry=[("1000", "6.41", "0"), ("4900", "0", "6.41")])),
        ("bank", dict(id="S103", date="2026-12-17", amount="-842.00", text="RETURNED ITEM ACH MONON COFFEE CO"),
         dict(kind="returned_payment", entry=[("4020", "842.00", "0"), ("1000", "0", "842.00")],
              note="customer payment returned: reverse the receipt and ask the customer; treated as a sales reversal "
                   "because Lakeview books wholesale on cash receipt")),
        ("bank", dict(id="S104", date="2026-12-17", amount="-12.00", text="RETURNED ITEM FEE"),
         dict(kind="bank_only", entry=[("6145", "12.00", "0"), ("1000", "0", "12.00")])),
        ("book", dict(id="K104", date="2026-12-11", amount="-2140.55", text="Sysco Indianapolis"),
         dict(kind="duplicate_book", entry="reverse K104")),
        ("pair", (dict(id="S105", date="2026-12-08", amount="-1245.00", text="GORDON FOOD SERVICE #7714"),
                  dict(id="K105", date="2026-12-08", amount="-1254.00", text="Gordon Food Service")),
         dict(kind="transposition", entry=[("1000", "9.00", "0"), ("5000", "0", "9.00")],
              note="book shows 1,254.00, bank and invoice 1,245.00: correct ingredients by 9.00")),
    ]
    # the duplicate needs its original
    bank.append(dict(id="S106", date="2026-12-11", amount="-2140.55", text="SYSCO INDIANAPOLIS"))
    book.append(dict(id="K106", date="2026-12-11", amount="-2140.55", text="Sysco Indianapolis"))
    for where, row, g in ex:
        if where == "book":
            book.append(row)
            gold[row["id"]] = g
        elif where == "bank":
            bank.append(row)
            gold[row["id"]] = g
        else:
            bank.append(row[0])
            book.append(row[1])
            gold[row[0]["id"] + "+" + row[1]["id"]] = g
    return bank, book, gold


def write(path, rows, fields):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    h, f = feed(2025), feed(2026)
    write(HERE / "history_2025.csv", h, ["id", "date", "text", "amount", "gold"])
    write(HERE / "bank_2026.csv", f, ["id", "date", "text", "amount", "gold", "note"])
    bank, book, gold = december()
    write(HERE / "dec_bank.csv", bank, ["id", "date", "amount", "text"])
    write(HERE / "dec_book.csv", book, ["id", "date", "amount", "text"])
    (HERE / "dec_gold.json").write_text(json.dumps(gold, indent=1))
    from collections import Counter
    print("history", len(h), "feed", len(f), Counter(r["gold"] for r in f).most_common())


if __name__ == "__main__":
    main()
