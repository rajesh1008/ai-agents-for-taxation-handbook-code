"""Synthetic data for Casa Reyes Taqueria LLC (Fort Wayne), Oct 2025 - Jun 2026.

Writes bank.csv (what the bank says) and books.csv (what the old QBO file
says), with known problems injected and listed in injected.json, so the
cleanup diagnosis can be scored against the truth.
"""
import csv, json, random
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
MONTHS = [(2025, m) for m in (10, 11, 12)] + [(2026, m) for m in range(1, 7)]


def days(y, m):
    d = date(y, m, 1)
    while d.month == m:
        yield d
        d += timedelta(days=1)


def build(seed=7):
    rng = random.Random(seed)
    bank, books, injected = [], [], {"duplicates": [], "owner_as_sales": [], "missing_cash": [],
                                     "forced": [], "personal": []}
    n = 0
    def bid():
        nonlocal n; n += 1; return f"B{n:05d}"
    k = 0
    def kid():
        nonlocal k; k += 1; return f"Q{k:05d}"
    for (y, m) in MONTHS:
        categorised = (y, m) < (2026, 1)     # bookkeeper stopped after December
        for d in days(y, m):
            if d.weekday() == 0:             # closed Mondays
                continue
            gross = rng.randint(1500, 2600) * 100 + rng.choice([0, 25, 50, 75])
            net = gross - round(gross * 0.026) - 15          # Square fee in cents
            settle = d + timedelta(days=1)
            b = bid()
            bank.append({"id": b, "date": settle.isoformat(), "amount": f"{net / 100:.2f}",
                         "text": "SQUARE INC DEPOSIT"})
            books.append({"id": kid(), "date": settle.isoformat(), "amount": f"{net / 100:.2f}",
                          "payee": "Square deposit", "account": "Food Sales" if categorised else "Uncategorized Income"})
        # weekly cash deposits; three are missing from the books
        for i, d in enumerate([x for x in days(y, m) if x.weekday() == 4]):
            amt = f"{rng.randint(900, 1700)}.00"
            b = bid()
            bank.append({"id": b, "date": d.isoformat(), "amount": amt, "text": "DEPOSIT BRANCH 112"})
            if (y, m, i) in [(2025, 11, 2), (2026, 2, 1), (2026, 4, 3)]:
                injected["missing_cash"].append(b)
                continue
            books.append({"id": kid(), "date": d.isoformat(), "amount": amt, "payee": "Cash deposit",
                          "account": "Food Sales" if categorised else "Uncategorized Income"})
        outflows = [("SYSCO FORT WAYNE", "Food Purchases", -rng.randint(380000, 520000)),
                    ("US FOODS", "Food Purchases", -rng.randint(150000, 260000)),
                    ("GUSTO PAYROLL", "Payroll Expenses", -rng.randint(1650000, 1900000)),
                    ("GUSTO TAX", "Payroll Taxes", -rng.randint(150000, 190000)),
                    ("LANDMARK PROPERTIES RENT", "Rent", -520000),
                    ("INDIANA MICHIGAN POWER", "Utilities", -rng.randint(90000, 140000)),
                    ("NIPSCO GAS", "Utilities", -rng.randint(40000, 90000)),
                    ("IN DOR SALES TAX", "Sales Tax Payable", -rng.randint(1100000, 1400000)),
                    ("TOAST/SQUARE SUBSCRIPTION", "Software", -16900),
                    ("SERVICE CHARGE", "Bank Fees", -1500)]
        for day_no, (txt, acct, cents) in enumerate(outflows, start=3):
            d = date(y, m, min(day_no * 2, 28))
            b = bid()
            amt = f"{cents / 100:.2f}"
            bank.append({"id": b, "date": d.isoformat(), "amount": amt, "text": txt})
            books.append({"id": kid(), "date": d.isoformat(), "amount": amt, "payee": txt.title(),
                          "account": acct if categorised else "Uncategorized Expense"})
        # owner draws, some personal spending on the business card account
        d = date(y, m, 25)
        b = bid()
        bank.append({"id": b, "date": d.isoformat(), "amount": "-3000.00", "text": "ONLINE TRANSFER TO REYES T"})
        books.append({"id": kid(), "date": d.isoformat(), "amount": "-3000.00", "payee": "Transfer to Reyes T",
                      "account": "Owner Draws" if categorised else "Uncategorized Expense"})
        if m in (12, 3, 5):
            d = date(y, m, 18)
            b = bid()
            bank.append({"id": b, "date": d.isoformat(), "amount": "-642.18", "text": "TARGET T-1427 FORT WAYNE"})
            q = kid()
            books.append({"id": q, "date": d.isoformat(), "amount": "-642.18", "payee": "Target",
                          "account": "Supplies" if categorised else "Uncategorized Expense"})
            injected["personal"].append(q)
    # owner put $15,000 of savings in during a slow November; recorded as sales
    b = bid()
    bank.append({"id": b, "date": "2025-11-14", "amount": "15000.00", "text": "TRANSFER FROM SAVINGS REYES T"})
    q = kid()
    books.append({"id": q, "date": "2025-11-14", "amount": "15000.00", "payee": "Transfer from Reyes T savings",
                  "account": "Food Sales"})
    injected["owner_as_sales"].append(q)
    # the bank feed was reconnected on 3 Dec and re-imported six November lines
    nov = [r for r in books if r["date"].startswith("2025-11") and r["payee"] != "Square deposit"][:6]
    for r in nov:
        q = kid()
        books.append({**r, "id": q})
        injected["duplicates"].append(q)
    # the old bookkeeper forced October's reconciliation
    q = kid()
    books.append({"id": q, "date": "2025-10-31", "amount": "-1284.16", "payee": "Reconciliation adjustment",
                  "account": "Reconciliation Discrepancies"})
    injected["forced"].append(q)
    return bank, books, injected


if __name__ == "__main__":
    bank, books, injected = build()
    for name, rows, cols in [("bank.csv", bank, ["id", "date", "amount", "text"]),
                             ("books.csv", books, ["id", "date", "amount", "payee", "account"])]:
        with open(HERE / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(sorted(rows, key=lambda r: (r["date"], r["id"])))
    (HERE / "injected.json").write_text(json.dumps(injected, indent=1))
    print(len(bank), "bank lines;", len(books), "book lines")
