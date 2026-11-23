"""Lab 8, part 2: Lakeview's receivables and payables in August 2026.

- AR ageing for wholesale customers on 31 Aug 2026, and days sales outstanding.
- AP: three-way match on a flour order, duplicate-bill scan, and the 18 August
  payment-change email that turned out to be business email compromise.

Run from code/:  python -m chapters.ch08_ar_ap_payroll.lakeview_arap
"""
from datetime import date, datetime

from levy.core.money import D
from levy.arap.ageing import OpenItem, ageing, dso
from levy.arap.match import POLine, Receipt, InvoiceLine, Bill, three_way, duplicates
from levy.arap.vendor_change import ChangeRequest, ControlError, bec_signals

AR = [  # wholesale invoices (synthetic); terms net 15 for cafes, net 30 for the grocer
    OpenItem("Mulberry Cafe", "W-1041", date(2026, 7, 3), date(2026, 7, 18), "1180.00", "1180.00"),
    OpenItem("Mulberry Cafe", "W-1052", date(2026, 7, 17), date(2026, 8, 1), "1214.50", "600.00"),
    OpenItem("Mulberry Cafe", "W-1066", date(2026, 7, 31), date(2026, 8, 15), "1196.00"),
    OpenItem("Mulberry Cafe", "W-1079", date(2026, 8, 14), date(2026, 8, 29), "1232.25"),
    OpenItem("Mulberry Cafe", "W-1090", date(2026, 8, 28), date(2026, 9, 12), "1205.75"),
    OpenItem("Three Rivers Grocer", "W-0988", date(2026, 5, 15), date(2026, 6, 14), "2460.00"),
    OpenItem("Three Rivers Grocer", "W-1060", date(2026, 7, 24), date(2026, 8, 23), "2515.80"),
    OpenItem("Three Rivers Grocer", "W-1085", date(2026, 8, 21), date(2026, 9, 20), "2490.40"),
    OpenItem("St. Vincent Parish (events)", "W-1071", date(2026, 8, 7), date(2026, 8, 22),
             "865.00", "865.00"),
]

PO = [POLine("PO-0812", "Bread flour 50 lb", 40, "31.80"),
      POLine("PO-0812", "Pastry flour 50 lb", 12, "36.40"),
      POLine("PO-0812", "Cultured butter 36 lb", 6, "171.00")]
RCV = [Receipt("PO-0812", "Bread flour 50 lb", 40),
       Receipt("PO-0812", "Pastry flour 50 lb", 10),
       Receipt("PO-0812", "Cultured butter 36 lb", 6)]
INV = [InvoiceLine("Harvest Mill Supply", "HMS-22917", "PO-0812", "Bread flour 50 lb", 40, "31.80"),
       InvoiceLine("Harvest Mill Supply", "HMS-22917", "PO-0812", "Pastry flour 50 lb", 12, "36.40"),
       InvoiceLine("Harvest Mill Supply", "HMS-22917", "PO-0812", "Cultured butter 36 lb", 6, "178.50")]

BILLS = [Bill("B-301", "V-HMS", "HMS-22917", date(2026, 8, 10), "2779.80", "4471"),
         Bill("B-302", "V-ACE", "11873", date(2026, 8, 3), "312.40", "0915"),
         Bill("B-305", "V-HMS", "HMS-22790", date(2026, 7, 27), "2104.20", "4471"),
         Bill("B-309", "V-ACE", "INV-011873", date(2026, 8, 12), "312.40", "0915"),
         Bill("B-311", "V-FWP", "7730", date(2026, 8, 14), "486.00", "2206"),
         Bill("B-314", "V-FWP2", "7730", date(2026, 8, 20), "486.00", "2206")]

EMAIL = {"from": "accounts@harvestmi11supply.com", "reply_to": "hms.billing@outlook-mail.net",
         "body": ("Hi Maya, please note our updated banking details effective today. "
                  "Kindly pay invoice HMS-22917 ($2,779.80) to the new bank account below. "
                  "This is urgent as our old account is under audit. Please keep this "
                  "confidential and do not call the office, our phones are being upgraded.")}


def run(verbose=True):
    as_of = date(2026, 8, 31)
    rep = ageing(AR, as_of)
    exc = three_way(PO, RCV, INV)
    dups = duplicates(BILLS)
    flags = bec_signals(EMAIL["from"], EMAIL["reply_to"], {"harvestmillsupply.com"}, EMAIL["body"])
    req = ChangeRequest("Harvest Mill Supply", "8820", f"email from {EMAIL['from']}",
                        requested_by="levy", received=datetime(2026, 8, 18, 9, 12))
    blocked = []
    for step in (lambda: req.approve("levy", datetime(2026, 8, 18, 9, 13)),
                 lambda: req.callback("rohan.k", "+1-260-555-0187", "+1-260-555-0143",
                                      True, datetime(2026, 8, 18, 9, 20))):
        try:
            step()
        except ControlError as e:
            blocked.append(str(e))
    req.callback("rohan.k", "+1-260-555-0143", "+1-260-555-0143", False,
                 datetime(2026, 8, 18, 9, 31))
    if verbose:
        print("AR ageing at 31 Aug 2026")
        for party, row in rep.items():
            print(f"  {party:<28}" + "".join(f"{k}: {v:>8}  " for k, v in row.items() if v))
        aug = sum((D(i.amount) for i in AR if i.issued.month == 8), D(0))
        print(f"  August credit sales {aug}; DSO (open AR / Aug credit sales x 31):",
              dso(sum(rep['TOTAL'].values()), aug, 31), "days")
        print("\nThree-way match exceptions:", *exc, sep="\n  ")
        print("\nPossible duplicate bills:", *dups, sep="\n  ")
        print("\nBEC signals:", *flags, sep="\n  ")
        print("\nControl refusals:", *blocked, sep="\n  ")
        print("Change request final state:", req.state.value)
        for entry in req.log:
            print("  ", entry[0].strftime("%d %b %H:%M"), entry[1], "-", entry[2])
    return rep, exc, dups, flags, blocked, req


if __name__ == "__main__":
    run()
