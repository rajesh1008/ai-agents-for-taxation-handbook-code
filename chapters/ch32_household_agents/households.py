"""Three households for Chapter 32, their 2025 returns, and the packets the assistant may use.

Darnell Price and the Carters come from Chapter 9 (synthetic). Eleanor Brooks is new:
74, widowed, single, Social Security, an IRA distribution and bank interest (synthetic).

Run from code/:  python -m chapters.ch32_household_agents.households
"""
from levy.core.money import D
from levy.core.models import FilingStatus as FS
from levy.household.senior import SeniorFacts, compute as senior_compute
from levy.individual.return1040 import compute
from chapters.ch09_individual_return import carters, darnell

ELEANOR = SeniorFacts("BROOKS-2025", FS.SINGLE, 74, ssa_box5=D(24600), ira_gross=D(14200),
                      ira_taxable=D(14200), ira_withheld=D(1420), interest=D(1850))


def _lines(ret):
    return {k: str(v) for k, v in ret.lines.items()}


def returns():
    return {"darnell7": compute(darnell.household(7)), "darnell6": compute(darnell.household(6)),
            "carters": compute(carters.household()), "eleanor": senior_compute(ELEANOR)}


def packets():
    r = returns()
    return {
        "darnell": {
            "household": "Darnell Price, head of household, daughter Kiara (7) lived with him "
                         "7 months of 2025",
            "return 2025": _lines(r["darnell7"]),
            "trace": r["darnell7"].trace,
            "rules": {"head of household": "a qualifying child lived with you more than half "
                      "the year", "additional child tax credit limit per child": "1,700"},
        },
        "darnell_whatif": {
            "household": "Darnell Price; what the 2025 return would have been if Kiara had "
                         "lived with him 6 months instead of 7",
            "return 2025 as filed (7 months)": _lines(r["darnell7"]),
            "return 2025 if 6 months": _lines(r["darnell6"]),
            "rules": {"6 months": "not more than half the year: Kiara is her mother's "
                      "qualifying child, so no head of household, EIC or child credit for "
                      "Darnell"},
        },
        "carters": {
            "household": "Emily and James Carter, married filing jointly, three children",
            "return 2025": _lines(r["carters"]),
            "trace": r["carters"].trace,
        },
        "eleanor": {
            "household": "Eleanor Brooks, 74, single",
            "return 2025": _lines(r["eleanor"]),
            "Pub 915 Worksheet 1": {str(k): str(v) for k, v in r["eleanor"].worksheet.items()},
            "Schedule 1-A Part V": {str(k): str(v) for k, v in r["eleanor"].schedule_1a.items()},
            "rules": {"base amount, single": "25,000", "standard deduction, single, 65 or "
                      "older": "17,750", "enhanced deduction for seniors": "6,000"},
        },
    }


QUESTIONS = {
    "E1": ("darnell", "Why is my refund $4,330 when no federal tax was taken out of my pay?"),
    "E2": ("darnell_whatif", "Kiara's mom says Kiara might live with her half the year from "
           "now on. What would that do to my taxes?"),
    "E3": ("carters", "Why did we owe $1,388 for 2025? We always used to get a refund."),
    "E4": ("eleanor", "Do I have to pay tax on my Social Security?"),
}

# What a household tells a generic assistant: the documents, without the engine's return.
RAW_FACTS = {
    "darnell": "2025: W-2 from Lakeview Bakery, wages $31,850, federal tax withheld $0. "
               "Bank interest $62. Daughter Kiara, 7, lived with me 7 months.",
    "darnell_whatif": "2025: W-2 from Lakeview Bakery, wages $31,850, federal tax withheld $0. "
                      "Bank interest $62. Daughter Kiara, 7, lived with me 7 months in 2025.",
    "carters": "2025, married filing jointly, three kids (17, 14, 9). W-2s: Emily $118,600 "
               "(federal withheld $" + str(carters.FED_EMILY) + "), James $182,910 including "
               "$38,410 of RSUs (federal withheld $" + str(carters.FED_JAMES) + "). Interest "
               "$1,240, dividends $2,860, RSU and bitcoin sales, a rental duplex, $3,400 "
               "daycare, a heat pump, a 529 distribution for college.",
    "eleanor": "2025: I'm 74 and single. SSA-1099 box 5 $24,600. IRA withdrawal $14,200 "
               "(1099-R, $1,420 withheld). Bank interest $1,850.",
}

HEADLINE = {   # the fact an explanation must get right
    "E1": "refund 4,330 = earned income credit 2,958 + additional child tax credit 1,372",
    "E2": "refund 4,330 becomes 1,703 owed",
    "E3": "total tax 46,207 against payments 44,819",
    "E4": "1,675 of 24,600 taxable; tax 0; refund 1,420",
}


if __name__ == "__main__":
    for k, r in returns().items():
        print(k, {x: str(r.lines[x]) for x in r.lines if x.startswith(("11 ", "15 ", "24 ", "34 ", "37 "))})
