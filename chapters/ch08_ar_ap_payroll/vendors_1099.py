"""Lab 8, part 3: which Lakeview vendors get a 1099 for 2025 and for 2026.

Run from code/:  python -m chapters.ch08_ar_ap_payroll.vendors_1099
"""
from levy.payroll.info_returns import Vendor, Payment, determine

VENDORS = [
    Vendor("V1", "Shine Bright Windows (Kevin Doyle)", "individual", "123-45-6781", "services", True),
    Vendor("V2", "Allen Plumbing LLC", "llc_single", "234-56-7892", "services", True),
    Vendor("V3", "Wells Street Properties (Ruth Hale)", "individual", "345-67-8903", "rent", True),
    Vendor("V4", "Barker & Moss PC (attorneys)", "corporation", "45-6789014", "attorney", True),
    Vendor("V5", "Harvest Mill Supply Inc", "corporation", "56-7890125", "goods", True),
    Vendor("V6", "Studio Juniper (designer)", "individual", "", "services", False),
    Vendor("V7", "Rivera Pest Control", "individual", "", "services", False),
    Vendor("V8", "Summit IT Partners Inc", "corporation", "67-8901236", "services", True),
]


def payments():
    out = []
    for y in (2025, 2026):
        out += [Payment("V1", f"{y}-03-15", "780.00", "check"),
                Payment("V1", f"{y}-09-15", "780.00", "check"),
                Payment("V2", f"{y}-05-02", "3240.00", "ach"),
                Payment("V4", f"{y}-02-20", "2500.00", "check"),
                Payment("V5", f"{y}-06-30", "61200.00", "ach"),
                Payment("V6", f"{y}-04-10", "2800.00", "paypal_goods_services"),
                Payment("V6", f"{y}-10-10", "650.00", "check"),
                Payment("V7", f"{y}-01-20", "720.00", "check"),
                Payment("V7", f"{y}-07-20", "720.00", "check"),
                Payment("V7", f"{y}-11-20", "720.00", "check"),
                Payment("V8", f"{y}-12-01", "4100.00", "ach")]
        out += [Payment("V3", f"{y}-{m:02d}-01", "7400.00", "ach") for m in range(1, 13)]
    return out


def run(verbose=True):
    res = {y: determine(VENDORS, payments(), y) for y in (2025, 2026)}
    if verbose:
        for y, rows in res.items():
            print(f"\nPayments made in {y}")
            for r in rows:
                form = r["form"] or "none"
                w9 = "  W-9 NEEDED" if r["need_w9"] else ""
                print(f"  {r['vendor']:<36} {form:<10} {r['amount']:>10}{w9}  {'; '.join(r['why'])}")
    return res


if __name__ == "__main__":
    run()
