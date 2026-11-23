"""Lakeview Bakery's eleven employees, pay period ending 8 Aug 2026, paid Fri 14 Aug.
Synthetic. Hourly staff are paid biweekly; Maya Torres is the S-corp officer."""
from levy.core.money import D
from levy.payroll.us import Employee, W4

#   id, name, rate or salary, hours, W-4, WH-4 exemptions, dependents, 401(k)%, YTD gross
STAFF = [
    ("E01", "Maya Torres (officer)", "72000", None, W4("single"), 1, 0, "0.03"),
    ("E02", "Luis Ortega", "22.50", 80, W4("mfj", step3_credits=D(4400)), 2, 2, "0.03"),
    ("E03", "Hannah Kim", "19.00", 76, W4("single"), 1, 0, "0.03"),
    ("E04", "Darnell Price", "18.00", 72, W4("hoh", step3_credits=D(2200)), 1, 1, "0"),
    ("E05", "Grace Liu", "17.25", 64, W4("single"), 1, 0, "0.03"),
    ("E06", "Tom Becker", "16.50", 60, W4("single", step2_checked=True), 1, 0, "0"),
    ("E07", "Ana Silva", "16.00", 56, W4("single"), 1, 0, "0"),
    ("E08", "Jordan Ellis", "15.50", 48, W4("single"), 1, 0, "0"),
    ("E09", "Priya Nair", "15.50", 44, W4("mfj", step2_checked=True), 1, 0, "0"),
    ("E10", "Sam Whitfield", "15.00", 40, W4("single"), 0, 0, "0"),
    ("E11", "Elena Rossi", "15.00", 36, W4("single", step4c_extra=D(10)), 1, 0, "0"),
]
PERIOD = 16          # pay periods already paid in 2026 before 14 Aug (biweekly from 2 Jan)


def employees():
    out = []
    for i, name, rate, hours, w4, ex, dep, k in STAFF:
        gross = (D(rate) / 26) if hours is None else D(rate) * hours
        e = Employee(i, name, w4, wh4_exemptions=ex, wh4_dependents=dep,
                     pretax_401k_pct=D(k))
        out.append((e, gross.quantize(D("0.01"))))
    return out
