"""Generate Lakeview Bakery's synthetic 2025 journal (monthly summaries).

Deterministic: no randomness, so every number in Chapter 6 can be reproduced.
Cash basis: revenue when card/cash settles, expenses when paid.
"""
import csv
from pathlib import Path

HERE = Path(__file__).parent
SEASON = [0.78, 0.80, 0.92, 0.98, 1.02, 0.96, 0.94, 0.95, 0.99, 1.06, 1.22, 1.38]


def rows():
    n = 0
    def je(day, memo, lines, src):
        nonlocal n
        n += 1
        for acct, dr, cr in lines:
            yield {"id": f"JE{n:04d}", "date": day, "memo": memo, "account": acct,
                   "debit": dr, "credit": cr, "source": src}
    # opening balances at 31 Dec 2024 (from the 2024 return's Schedule L)
    yield from je("2024-12-31", "Opening balances", [
        ("1000", "41250.00", ""), ("1010", "8000.00", ""),
        ("1500", "96400.00", ""), ("1510", "", "38560.00"),
        ("2000", "", "6140.00"), ("2100", "", "5875.00"),
        ("2200", "", "4210.00"), ("2500", "", "22300.00"),
        ("3000", "", "1000.00"), ("3100", "", "67565.00")], "opening")
    for m, s in enumerate(SEASON, start=1):
        d = f"2025-{m:02d}-28"
        shop, online, whole = round(64500 * s), round(14500 * s), round(9800 * s)
        refunds = round((shop + online) * 0.006)
        gross = shop + online + whole
        fees = round((shop + online) * 0.029)
        stax = round((shop + online) * 0.07 * 0.55)   # taxable share of retail sales
        yield from je(d, f"Sales {d[:7]} (Square + Shopify + invoices)", [
            ("1050", f"{gross - refunds + stax}.00", ""),
            ("4000", "", f"{shop}.00"), ("4010", "", f"{online}.00"),
            ("4020", "", f"{whole}.00"), ("4090", f"{refunds}.00", ""),
            ("2100", "", f"{stax}.00")], "square+shopify")
        yield from je(d, f"Card settlements {d[:7]}", [
            ("1000", f"{gross - refunds + stax - fees}.00", ""),
            ("6140", f"{fees}.00", ""),
            ("1050", "", f"{gross - refunds + stax}.00")], "bank")
        yield from je(d, f"Remit Indiana sales tax {d[:7]}", [
            ("2100", f"{stax}.00", ""), ("1000", "", f"{stax}.00")], "bank")
        ingr, pack, ship = round(gross * 0.27), round(gross * 0.035), round(online * 0.11)
        yield from je(d, f"Suppliers {d[:7]}", [
            ("5000", f"{ingr}.00", ""), ("5010", f"{pack}.00", ""),
            ("5020", f"{ship}.00", ""), ("1000", "", f"{ingr + pack + ship}.00")], "bank")
        wages = round(24800 * (0.9 + 0.1 * s))
        officer = 6000
        ptax = round((wages + officer) * 0.0765) + 95
        yield from je(d, f"Payroll {d[:7]} (Gusto)", [
            ("6000", f"{officer}.00", ""), ("6010", f"{wages}.00", ""),
            ("6020", f"{ptax}.00", ""), ("1010", "", f"{wages + officer + ptax}.00")], "gusto")
        yield from je(d, f"Fund payroll account {d[:7]}", [
            ("1010", f"{wages + officer + ptax}.00", ""),
            ("1000", "", f"{wages + officer + ptax}.00")], "bank")
        fixed = [("6100", 7400), ("6110", round(2100 * (0.85 + 0.15 * s))), ("6030", 3850),
                 ("6040", round((wages + officer) * 0.03)), ("6160", 940), ("6210", 410),
                 ("6130", 1200 if m in (2, 5, 11, 12) else 450),
                 ("6180", 118), ("2500", 0)]
        loan_principal = 1740
        lines = [(a, f"{v}.00", "") for a, v in fixed if v]
        lines += [("2500", f"{loan_principal}.00", "")]
        total = sum(v for _, v in fixed) + loan_principal
        lines += [("1000", "", f"{total}.00")]
        yield from je(d, f"Overheads and loan {d[:7]}", lines, "bank")
        if m in (3, 6, 9, 12):
            yield from je(d, f"Distribution to Maya Torres Q{m // 3}", [
                ("3200", "9000.00", ""), ("1000", "", "9000.00")], "bank")
    # one-off items that make the chapter interesting
    yield from je("2025-03-17", "Deck oven (Rational), delivered 14 Mar", [
        ("1500", "38900.00", ""), ("1000", "", "38900.00")], "bank")
    yield from je("2025-04-09", "Repair walk-in cooler compressor", [
        ("6120", "4180.00", ""), ("2000", "", "4180.00")], "card")
    yield from je("2025-06-12", "Indiana DOR late-filing penalty, Feb sales tax", [
        ("6195", "214.00", ""), ("1000", "", "214.00")], "bank")
    yield from je("2025-07-30", "Client and supplier lunches (Q1-Q2)", [
        ("6150", "1860.00", ""), ("2000", "", "1860.00")], "card")
    yield from je("2025-11-20", "Donated bread to food bank (cash gift)", [
        ("6200", "2500.00", ""), ("1000", "", "2500.00")], "bank")
    yield from je("2025-12-15", "Uncategorised card charges", [
        ("6999", "3312.47", ""), ("2000", "", "3312.47")], "card")
    yield from je("2025-12-31", "Pay down credit card", [
        ("2000", "9000.00", ""), ("1000", "", "9000.00")], "bank")
    yield from je("2025-12-31", "Interest on savings sweep", [
        ("1000", "312.00", ""), ("4900", "", "312.00")], "bank")
    yield from je("2025-12-31", "Book depreciation 2025 (straight line, 7 yrs)", [
        ("6190", "18171.00", ""), ("1510", "", "18171.00")], "adjusting")


if __name__ == "__main__":
    out = HERE / "lakeview_2025_journal.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "date", "memo", "account", "debit", "credit", "source"])
        w.writeheader()
        for r in rows():
            w.writerow(r)
    print("wrote", out)
