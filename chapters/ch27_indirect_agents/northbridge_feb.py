"""Northbridge India Pvt Ltd: the February 2027 GST month.

GSTR-2B for February is generated on 14 March 2027; GSTR-3B is due
on 20 March 2027. Synthetic data and GSTINs (check characters
computed). Run from code/:
    python -m chapters.ch27_indirect_agents.northbridge_feb
"""
from datetime import date

from levy.core.money import D, ZERO
from levy.indirect.gst import Invoice, reconcile, split, utilise
from levy.indirect.itc_agent import claim_by_head, plan
from chapters.ch11_indirect_tax.india_gst import gstin, NBI

TODAY = date(2027, 3, 15)
RATE = D("0.18")
S1, S2, S3, S4, S5 = (gstin("27", "AAFCS1932P"),
                      gstin("24", "AAGCT7781M"),
                      gstin("27", "AACCM2047R"),
                      gstin("33", "AABCK5512H"),
                      gstin("29", "AADCR6620Q"))
SUPPLIER = {S1: "Shree Precision Castings", S2: "Tapi Forgings",
            S3: "Mahalaxmi Components", S4: "Kaveri Bearings",
            S5: "Rajeshwari Seals"}

SALES = [   # number, place-of-supply state, taxable value
    ("NBI/26-27/0702", "27", D(1980000)),
    ("NBI/26-27/0715", "29", D(3120000)),
    ("NBI/26-27/0731", "27", D(640000)),
]
BOOKS = [
    Invoice(S1, "SPL-8120", date(2027, 2, 3), D(910000),
            cgst=D(81900), sgst=D(81900)),
    Invoice(S2, "TF/2371", date(2027, 2, 8), D(1360000),
            igst=D(244800)),
    Invoice(S3, "MC-1130", date(2027, 2, 15), D(220000),
            cgst=D(19800), sgst=D(19800)),
    Invoice(S4, "K-58102", date(2027, 2, 22), D(455000),
            igst=D(81900)),
    Invoice(S5, "RS/25-26/0912", date(2026, 2, 18), D(180000),
            igst=D(32400)),
]
GSTR2B = [
    Invoice(S1, "SPL-8120", date(2027, 2, 3), D(910000),
            cgst=D(81900), sgst=D(81900)),
    Invoice(S2, "TF/2371", date(2027, 2, 8), D(1306000),
            igst=D(235080)),                       # supplier typo
    Invoice(S3, "MC-1130", date(2027, 2, 15), D(220000),
            cgst=D(19800), sgst=D(19800)),         # goods not in yet
    Invoice(S5, "RS/25-26/0912", date(2026, 2, 18), D(180000),
            igst=D(32400)),                        # filed a year late
    Invoice(S3, "MC-1162", date(2027, 2, 26), D(64000),
            cgst=D(5760), sgst=D(5760)),           # not in our books
]                                     # K-58102 missing (not filed)
RECEIVED = {"SPL-8120": True, "TF/2371": True, "MC-1130": False,
            "K-58102": True, "RS/25-26/0912": True}


def run(verbose=True):
    out_tax = {"IGST": ZERO, "CGST": ZERO, "SGST": ZERO}
    for no, pos, val in SALES:
        for k, v in split(NBI, pos, val, RATE).items():
            out_tax[k] += v
    rows = reconcile(BOOKS, GSTR2B)
    acts = plan(rows, BOOKS, GSTR2B, RECEIVED, TODAY)
    itc = claim_by_head(acts, BOOKS, GSTR2B)
    steps, cash, left = utilise(out_tax, itc)
    if verbose:
        for a in acts:
            print(f"  {a.number:<14}{a.status:<17}claim {a.claim:>9,}"
                  f"  {a.ims}\n      {'; '.join(a.reasons)}"
                  f"{'  | ' + a.follow_up if a.follow_up else ''}"
                  f"{'  | ' + a.deadline if a.deadline else ''}")
        print("output tax", {k: str(v) for k, v in out_tax.items()})
        print("ITC claimed", {k: str(v) for k, v in itc.items()})
        print("cash", {k: str(v) for k, v in cash.items()},
              "carried", {k: str(v) for k, v in left.items()})
    return out_tax, rows, acts, itc, cash, left


if __name__ == "__main__":
    run()
