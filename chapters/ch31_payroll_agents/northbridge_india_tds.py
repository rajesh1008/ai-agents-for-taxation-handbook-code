"""Northbridge Components (India) Pvt Ltd: non-salary TDS for Q1 of tax year 2027-28.

Synthetic payees and amounts; real rules (levy.payroll.india_tds and its sources). The
quarterly statement is Form 140, due 31 July 2027; certificates in Form 131 by 15 August.
Northbridge India is a company, so it is a "specified" and "designated" person for the
rows below. GOLD lists the six defects a reviewer should find before filing.

Run from code/:  python -m chapters.ch31_payroll_agents.northbridge_india_tds
"""
from datetime import date

from levy.core.money import D
from levy.payroll.india_tds import Row, Challan, check, required

FORM_140_DUE = date(2027, 7, 31)
FORM_131_DUE = date(2027, 8, 15)

ROWS = [
    Row("R01", "Kaveri Facilities Pvt Ltd", "AABCK4471M", False, "contract",
        date(2027, 4, 12), D(120000), D(2400), "C-APR"),
    Row("R02", "Shree Ganesh Transport (Ganesh Pawar)", "BQWPP6203K", True, "contract",
        date(2027, 4, 19), D(45000), D(450), "C-APR"),
    Row("R03", "Deshmukh & Associates LLP", "AAKFD2290Q", False, "professional",
        date(2027, 4, 26), D(240000), D(24000), "C-APR"),
    Row("R04", "Prestige Tech Park Pvt Ltd", "AACCP8812H", False, "rent_building",
        date(2027, 4, 30), D(350000), D(35000), "C-APR"),
    Row("R05", "Sai Electricals (Sachin Jadhav)", "AXJPJ5518D", True, "contract",
        date(2027, 4, 22), D(25000), D(0), ""),
    Row("R06", "Prestige Tech Park Pvt Ltd", "AACCP8812H", False, "rent_building",
        date(2027, 5, 31), D(350000), D(35000), "C-MAY"),
    Row("R07", "Precision Gauges Pvt Ltd", "AADCP3307R", False, "contract",
        date(2027, 5, 14), D(80000), D(800), "C-MAY"),
    Row("R08", "Anil Kulkarni", "", True, "professional",
        date(2027, 5, 20), D(75000), D(7500), "C-MAY"),
    Row("R09", "Sai Electricals (Sachin Jadhav)", "AXJPJ5518D", True, "contract",
        date(2027, 5, 24), D(28000), D(0), ""),
    Row("R10", "Prestige Tech Park Pvt Ltd", "AACCP8812H", False, "rent_building",
        date(2027, 6, 30), D(350000), D(35000), "C-JUN"),
    Row("R11", "Meera Joshi", "ABCPJ1234", True, "professional",
        date(2027, 6, 8), D(60000), D(6000), "C-JUN"),
    Row("R12", "Sai Electricals (Sachin Jadhav)", "AXJPJ5518D", True, "contract",
        date(2027, 6, 10), D(29000), D(0), ""),
    Row("R13", "Sai Electricals (Sachin Jadhav)", "AXJPJ5518D", True, "contract",
        date(2027, 6, 24), D(26000), D(0), ""),
    Row("R14", "Infosphere Analytics Pvt Ltd", "AAFCI7764B", False, "technical",
        date(2027, 6, 15), D(150000), D(3000), "C-JUN"),
]
CHALLANS = [
    Challan("C-APR", date(2027, 5, 6), D(61850), 4),
    Challan("C-MAY", date(2027, 6, 9), D(43300), 5),
    Challan("C-JUN", date(2027, 7, 6), D(42000), 6),
]
GOLD = {
    "D1": ("R07", "contract to a company at 1%; 2% applies (Rs 1,600)"),
    "D2": ("R08", "no PAN: 20% applies (Rs 15,000)"),
    "D3": ("R11", "PAN has nine characters: invalid, so 20% applies (Rs 12,000)"),
    "D4": ("R13", "aggregate to Sai Electricals passes Rs 1,00,000: 1% on Rs 1,08,000"),
    "D5": ("C-MAY", "May deposit on 9 June; due 7 June"),
    "D6": ("C-JUN", "June challan Rs 42,000 against Rs 44,000 deducted"),
}


def gold_hits(found):
    """Map the checker's findings onto the six gold defects."""
    refs = {}
    for f in found:
        refs.setdefault(f["ref"], []).append(f["defect"])
    hits = {
        "D1": any("short" in d for d in refs.get("R07", [])),
        "D2": any("short" in d for d in refs.get("R08", [])),
        "D3": any("PAN" in d for d in refs.get("R11", [])),
        "D4": any("short" in d for d in refs.get("R13", [])),
        "D5": any("late" in d for r in ("R06", "R07", "R08") for d in refs.get(r, [])),
        "D6": any("short" in d for d in refs.get("C-JUN", [])),
    }
    return hits


def run(verbose=True):
    found = check(ROWS, CHALLANS)
    exp = required(ROWS)
    if verbose:
        for f in found:
            print(f["ref"], f["defect"])
        print("gold:", gold_hits(found))
        print("R13 expected:", exp["R13"])
    return found


if __name__ == "__main__":
    run()
