"""Chapter 7 lab: diagnose, plan, fix and prove a nine-month restaurant cleanup.

Run from code/:  python -m chapters.ch07_close.casa_reyes
"""
import csv
import json
from collections import Counter
from datetime import date
from pathlib import Path

from levy.close.cleanup import apply_rules, diagnose, payee_rules
from levy.close.recon import Txn, match, report
from levy.core.money import D, ZERO

HERE = Path(__file__).parent
OPENING = D("18400.00")          # bank and book balance at 30 Sep 2025, last reconciled month
MONTHS = ["2025-10", "2025-11", "2025-12", "2026-01", "2026-02", "2026-03",
          "2026-04", "2026-05", "2026-06"]


def load():
    with open(HERE / "bank.csv") as f:
        bank = [Txn(r["id"], date.fromisoformat(r["date"]), r["amount"], r["text"]) for r in csv.DictReader(f)]
    with open(HERE / "books.csv") as f:
        books = list(csv.DictReader(f))
    return bank, books, json.loads((HERE / "injected.json").read_text())


def month_end(m):
    y, mo = map(int, m.split("-"))
    nxt = date(y + (mo == 12), mo % 12 + 1, 1)
    from datetime import timedelta
    return nxt - timedelta(days=1)


def reconcile_months(bank, books, label):
    """Reconcile each month cumulatively; return list of (month, difference)."""
    rows = []
    for m in MONTHS:
        end = month_end(m)
        b = [t for t in bank if t.date <= end]
        k = [Txn(r["id"], date.fromisoformat(r["date"]), r["amount"], r["payee"])
             for r in books if date.fromisoformat(r["date"]) <= end]
        res = match(b, k)
        stmt = OPENING + sum((t.amount for t in b), ZERO)
        book_bal = OPENING + sum((t.amount for t in k), ZERO)
        rep = report(res, end, stmt, book_bal)
        rows.append((m, rep))
    print(f"\n{label}")
    print(f"{'month':8} {'statement':>11} {'books':>11} {'in transit':>10} {'outstanding':>11} {'bank-only':>10} {'diff':>6} {'stale':>5} {'clean':>5}")
    for m, r in rows:
        print(f"{m:8} {r.statement_balance:>11,} {r.book_balance:>11,} {r.deposits_in_transit:>10,} "
              f"{r.outstanding_payments:>11,} {r.bank_only:>10,} {r.difference:>6,} {len(r.stale):>5} {str(r.reconciled):>5}")
    return rows


def fix(bank, books, findings):
    """Apply the approved cleanup plan. Each fix records its evidence."""
    by = {f.code: f for f in findings}
    fixed, log = [], []
    drop = set(by["DUP"].items) | set(by["FRC"].items)
    for r in books:
        if r["id"] in drop:
            log.append((r["id"], "removed", "duplicate import" if r["id"] in by["DUP"].items
                        else "forced adjustment reversed after missing items found"))
            continue
        r = dict(r)
        if r["id"] in by.get("OWN", ()).items if "OWN" in by else False:
            r["account"] = "Owner Contributions"
            log.append((r["id"], "reclassified", "owner transfer is equity, not sales; bank memo + T. Reyes"))
        fixed.append(r)
    for t in [t for t in bank if t.id in by["MIS"].items]:
        fixed.append({"id": "FIX-" + t.id, "date": t.date.isoformat(), "amount": str(t.amount),
                      "payee": t.text.title(), "account": "Food Sales" if t.amount > 0 else "Bank Fees"})
        log.append(("FIX-" + t.id, "added", f"bank line {t.id} missing from books"))
    return fixed, log


def main():
    bank, books, injected = load()
    print(f"bank lines {len(bank)}, book lines {len(books)}")
    findings = diagnose(books, bank, MONTHS)
    print("\nDIAGNOSIS (no changes made)")
    for f in findings:
        print(f"  {f.code}  {f.title:<40} {f.count:>4} items  ${abs(D(f.amount)):>11,}   {f.tax_effect}")
    truth = {"DUP": set(injected["duplicates"]), "FRC": set(injected["forced"]),
             "OWN": set(injected["owner_as_sales"]), "MIS": set(injected["missing_cash"])}
    print("\nDetection against injected truth:")
    for code, want in truth.items():
        got = set(next((f.items for f in findings if f.code == code), ()))
        print(f"  {code}: found {len(got & want)}/{len(want)}  false positives {len(got - want)}")
    print("  personal spending flagged by rules: 0/%d (needs the owner)" % len(injected["personal"]))
    reconcile_months(bank, books, "BEFORE: monthly reconciliation")
    fixed, log = fix(bank, books, findings)
    print("\nFixes applied:", Counter(a for _, a, _ in log))
    rows = reconcile_months(bank, fixed, "AFTER: monthly reconciliation")
    print("\nAll nine months reconcile:", all(r.reconciled for _, r in rows))
    unc = [r for r in fixed if r["account"].startswith("Uncategorized")]
    print(f"Still uncategorised (Jan-Jun 2026): {len(unc)} lines, ${sum(abs(D(r['amount'])) for r in unc):,}")
    rules = payee_rules([r for r in fixed if r["date"] < "2026-01-01"])
    props, unknown = apply_rules(fixed, rules)
    print(f"Payee rules learned from Oct-Dec: {len(rules)}; proposals {len(props)}; unknown {len(unknown)}")
    target = [p for p in props if p[1].lower() == "target"]
    print("Target purchases proposed as:", {p[2] for p in target}, f"({len(target)} lines) <- history's mistake repeated")


if __name__ == "__main__":
    main()
