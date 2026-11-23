"""Northbridge India Pvt Ltd (Pune, Maharashtra): September 2026 GST.

Invoices out (split, IRN, e-way bill), GSTR-2B reconciliation of purchases, and ITC set-off.
Synthetic data and GSTINs (check characters computed). Run from code/:
    python -m chapters.ch11_indirect_tax.india_gst
"""
from datetime import date

from levy.core.money import D, ZERO
from levy.indirect.gst import (Invoice, eway_bill_required, gstin_check_char, irn,
                               irp_deadline_applies, einvoice_required, reconcile, split,
                               utilise)


def gstin(state, pan, n="1"):
    first = f"{state}{pan}{n}Z"
    return first + gstin_check_char(first)


NBI = gstin("27", "AABCN4821K")              # Northbridge India, Maharashtra
AATO = D(1800000000)                          # Rs 180 crore
RATE = D("0.18")                              # from the HSN rate master

SALES = [   # (number, date, customer, place-of-supply state, taxable value)
    ("NBI/26-27/0418", date(2026, 9, 4), "Pune assembler", "27", D(1450000)),
    ("NBI/26-27/0431", date(2026, 9, 11), "Bengaluru OEM", "29", D(2380000)),
    ("NBI/26-27/0447", date(2026, 9, 22), "Chakan workshop", "27", D(42000)),
]
EXPORT = ("NBI/26-27/0452", date(2026, 9, 28), "Northbridge GmbH (export under LUT)", D(3100000))

S1, S2, S3, S4 = (gstin("27", "AAFCS1932P"), gstin("24", "AAGCT7781M"),
                  gstin("27", "AACCM2047R"), gstin("33", "AABCK5512H"))
BOOKS = [
    Invoice(S1, "SPL-7781", date(2026, 9, 2), D(820000), cgst=D(73800), sgst=D(73800)),
    Invoice(S2, "TF/2209", date(2026, 9, 9), D(1240000), igst=D(223200)),
    Invoice(S3, "MC-0912", date(2026, 9, 12), D(96000), cgst=D(8640), sgst=D(8640)),
    Invoice(S4, "K-55613", date(2026, 9, 25), D(410000), igst=D(73800)),
]
GSTR2B = [
    Invoice(S1, "SPL-7781", date(2026, 9, 2), D(820000), cgst=D(73800), sgst=D(73800)),
    Invoice(S2, "TF/2209", date(2026, 9, 9), D(1204000), igst=D(216720)),   # supplier typo
    Invoice(S3, "MC-0912", date(2026, 9, 12), D(96000), cgst=D(8640), sgst=D(8640)),
    Invoice(S3, "MC-0935", date(2026, 9, 26), D(58000), cgst=D(5220), sgst=D(5220)),
]                                       # K-55613 missing (supplier's GSTR-1 not yet filed)


def run(verbose=True):
    out_tax = {"IGST": ZERO, "CGST": ZERO, "SGST": ZERO}
    if verbose:
        print(f"Northbridge India GSTIN {NBI}; e-invoicing required: {einvoice_required(AATO)};"
              f" 30-day IRP limit: {irp_deadline_applies(AATO)}")
    for no, d, cust, pos, val in SALES:
        t = split(NBI, pos, val, RATE)
        for k in out_tax:
            out_tax[k] += t[k]
        if verbose:
            print(f"  {no} {cust:<18} POS {pos}  {t}  e-way bill: {eway_bill_required(val + sum(t.values()))}"
                  f"\n      IRN {irn(NBI, d, 'INV', no)[:16]}...")
    if verbose:
        print(f"  {EXPORT[0]} {EXPORT[2]}: zero-rated, no IGST paid (LUT)")
    rows = reconcile(BOOKS, GSTR2B)
    itc = {"IGST": ZERO, "CGST": ZERO, "SGST": ZERO}
    for r in rows:
        if r.status in ("MATCHED", "MISMATCH"):
            src = next(i for i in BOOKS if i.number == r.number)
            other = next(i for i in GSTR2B if i.number == r.number)
            for k in itc:
                itc[k] += min(getattr(src, k.lower()), getattr(other, k.lower()))
    steps, cash, left = utilise(out_tax, itc)
    if verbose:
        print("GSTR-2B reconciliation (September 2026):")
        for r in rows:
            print(f"  {r.number:<10}{r.status:<17}ITC {r.itc_claimable:>10,}  {r.detail}")
        print(f"Output tax {dict(out_tax)}\nITC claimable {dict(itc)}")
        print(f"Set-off {[(a, b, str(c)) for a, b, c in steps]}")
        print(f"Cash payable {dict(cash)}  credit carried {dict(left)}  "
              f"(GSTR-3B due Tue 20 Oct 2026)")
    return out_tax, rows, itc, cash, left


if __name__ == "__main__":
    run()
