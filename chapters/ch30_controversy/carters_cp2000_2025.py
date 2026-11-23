"""The Carters' CP2000 for tax year 2025 (synthetic), dated Monday 7 June 2027.

The 2025 return is Chapter 9's, prepared by Ashgrove. The notice lists five information
returns. Two were genuinely missing from the file Ashgrove received; three are matching
artefacts. The proposed and correct changes are both computed with Chapter 9's engine:
the notice's view by adding every item, the correct view by adding only the two omitted.

Run from code/:  python -m chapters.ch30_controversy.carters_cp2000_2025
"""
from dataclasses import replace
from datetime import date

from levy.core.money import D
from levy.individual.return1040 import compute
from levy.controversy.reconcile import InfoReturn, FileFacts, reconcile
from chapters.ch09_individual_return.carters import household

NOTICE_DATE = date(2027, 6, 7)           # Monday
RESPOND_BY = date(2027, 7, 7)            # 30 days, per the notice

ITEMS = [
    InfoReturn("I1", "1099-INT", "Hoosier Heritage Credit Union", "Emily Carter", "1",
               D("186.00")),
    InfoReturn("I2", "1099-MISC", "Meridian Advisory Panels LLC", "Emily Carter", "3",
               D("1500.00"), note="honorarium, clinical advisory panel"),
    InfoReturn("I3", "1099-DIV", "Fidelis Brokerage", "James Carter", "1a", D("2860.00"),
               note="original form; a corrected form was issued in March 2026"),
    InfoReturn("I4", "1099-G", "Indiana Department of Revenue", "James Carter", "2",
               D("1120.00"), note="2024 state income tax refund"),
    InfoReturn("I5", "1099-Q", "Indiana529 Direct", "James Carter", "1", D("8000.00"),
               note="gross distribution; box 2 earnings $2,140.00; beneficiary Noah"),
]
QTP_EARNINGS = D("2140.00")
CORRECTED_DIV = InfoReturn("I3c", "1099-DIV", "Fidelis Brokerage", "James Carter", "1a",
                           D("2860.00"), corrected=True,
                           note="CORRECTED box checked; box 7 foreign tax added")

FILE = FileFacts(
    on_return={"Fidelis Brokerage|1a": D("2860.00"), "Bank of Fishers|1": D("1240.00")},
    prior_year_standard_deduction=True,      # 2024 return, prepared by James: standard
    qualified_expenses={"Indiana529 Direct": D("9600.00")},   # Noah's 2025 tuition
    corrected_forms=[CORRECTED_DIV])

EXHIBITS = {
    "EX-1": "Form 2848, Ashgrove Tax & Advisory LLP, tax years 2023-2026",
    "EX-2": "2025 Form 1040 as filed, with Schedule B (Fidelis dividends $2,860)",
    "EX-3": "Fidelis 2025 Form 1099-DIV, CORRECTED, issued March 2026, and the original",
    "EX-4": "2024 Form 1040 page 1: standard deduction $29,200 on line 12",
    "EX-5": "Indiana529 Direct 2025 Form 1099-Q and St. Brendan High School 2025 tuition "
            "statements, $9,600 paid for Noah",
    "EX-6": "Hoosier Heritage Credit Union 2025 Form 1099-INT ($186) and Meridian "
            "Advisory Panels 2025 Form 1099-MISC ($1,500)",
}
EX_FOR_RULE = {"DUP": "EX-3", "RETURN": "EX-2", "PRIOR": "EX-4", "QTP": "EX-5",
               "I1": "EX-6", "I2": "EX-6"}

GOLD = {"I1": True, "I2": True, "I3": False, "I4": False, "I5": False}   # agree?


def proposed_and_correct():
    h = household()
    base = compute(h).lines["24 total tax"]
    irs = replace(h, interest=h.interest + D(186),
                  ordinary_dividends=h.ordinary_dividends + D(2860),
                  qualified_dividends=h.qualified_dividends + D(2410),
                  other_income=D(1500) + D(1120) + QTP_EARNINGS)
    irs_tax = compute(irs).lines["24 total tax"] + (QTP_EARNINGS * D("0.10")).quantize(D(1))
    right = replace(h, interest=h.interest + D(186), other_income=D(1500))
    right_tax = compute(right).lines["24 total tax"]
    return {"base": base, "proposed_total": irs_tax, "proposed_increase": irs_tax - base,
            "correct_total": right_tax, "correct_increase": right_tax - base,
            "qtp_additional_tax": (QTP_EARNINGS * D("0.10")).quantize(D(1))}


def positions():
    return reconcile(ITEMS, FILE, EX_FOR_RULE)


def run(verbose=True):
    r = proposed_and_correct()
    ps = positions()
    if verbose:
        for k, v in r.items():
            print(f"{k:20s} {v}")
        for p in ps:
            print(p.iid, p.rule, "agree" if p.agree else "disagree", p.exhibits)
    return r, ps


if __name__ == "__main__":
    run()
