"""Year-round organiser: the documents a household should expect, and dated nudges.

Expected documents come from last year's facts, as in Chapter 15's readiness check, with the
furnishing dates moved off weekends and holidays by levy.calendar. Nudges are rules with a
date, a reason and the engine's numbers; a nudge explains and never decides.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date

from ..calendar.deadlines import next_business_day
from ..core.money import D, ZERO
from ..documents.readiness import Expected


def _by(year, month, day):
    return next_business_day(date(year, month, day)).isoformat()


def expected_documents(h, filing_year: int):
    """h is a levy.individual Household or a levy.household.senior SeniorFacts."""
    jan, feb = _by(filing_year, 1, 31), _by(filing_year, 2, 15)
    out = []
    for w in getattr(h, "w2s", []):
        out.append(Expected(f"W-2:{w.employer}", "W-2", w.employer, "line 1a", jan))
        if getattr(w, "box14", None) and "RSU" in w.box14:
            out.append(Expected(f"RSU supplemental:{w.employer}", "RSU statement", w.employer,
                                "Form 8949 basis for vested shares", feb))
    if getattr(h, "interest", ZERO):
        out.append(Expected("1099-INT", "1099-INT", "bank or broker", "line 2b", jan))
    if getattr(h, "ordinary_dividends", ZERO):
        out.append(Expected("1099-DIV", "1099-DIV", "broker", "line 3b", feb))
    for src in sorted({s.source for s in getattr(h, "sales", [])}):
        form = "1099-DA" if "DA" in src else "1099-B"
        out.append(Expected(f"{form}:{src}", form, src, "Form 8949 / Schedule D", feb))
    if getattr(h, "basis_records", None):
        out.append(Expected("basis records", "trade history", "exchange",
                            "basis where the 1099-DA shows none", feb))
    for r in getattr(h, "rentals", []):
        out.append(Expected(f"rental records:{r.address}", "rent roll and expenses", "client",
                            "Schedule E", jan))
    it = getattr(h, "itemized", None)
    if it is not None and it.mortgage_interest:
        out.append(Expected("1098", "1098", "lender", "Schedule A comparison", jan))
    if getattr(h, "care_expenses", ZERO):
        out.append(Expected("care provider", "provider name, TIN and amount", "client",
                            "Form 2441", jan))
    if getattr(h, "qualified_529_distribution", ZERO):
        out.append(Expected("1099-Q", "1099-Q", "529 plan", "529 earnings", jan))
        out.append(Expected("1098-T", "1098-T and receipts", "college", "qualified expenses", jan))
    if getattr(h, "heat_pump_cost", ZERO):
        out.append(Expected("QMID", "manufacturer QMID", "installer", "Form 5695 (any new item)",
                            jan))
    for d in getattr(h, "dependents", []):
        if getattr(d, "months_lived_with_taxpayer", 12) < 12:
            out.append(Expected(f"residency:{d.first_name}", "record of nights, school or "
                                "medical address", "client", "filing status, EIC, CTC", jan))
    if getattr(h, "ssa_box5", ZERO):
        out.append(Expected("SSA-1099", "SSA-1099", "Social Security Administration",
                            "line 6a", jan))
    if getattr(h, "ira_gross", ZERO):
        out.append(Expected("1099-R", "1099-R", "IRA custodian", "lines 4a and 4b", jan))
    return out


@dataclass(frozen=True)
class Nudge:
    when: str
    topic: str
    text: str
    decides: bool = False      # always False; a test pins it


def nudges(household_id: str, year: int, *, owed=ZERO, prior_agi=ZERO, prior_tax=ZERO,
           dependents=(), age=None, custody_months=None, ira_withheld=ZERO, total_tax=None):
    """Rules for the year after `year`'s return. Amounts come from the engine's return."""
    out = []
    nxt = year + 1
    if owed >= D(1000):
        pct = "110%" if prior_agi > D(150000) else "100%"
        out.append(Nudge("when the return is filed", "withholding",
                         f"You owed ${owed:,} for {year}. A balance of $1,000 or more can bring "
                         f"an underpayment penalty unless withholding and estimates reach a "
                         f"safe harbour; one of them, for you, is {pct} of {year}'s tax of "
                         f"${prior_tax:,}. A person at the firm can check your W-4."))
    for d in dependents:
        if d.age_at_year_end + 1 == 17:
            out.append(Nudge("when the return is filed", "child tax credit",
                             f"{d.first_name} turns 17 in {nxt}. The child tax credit ends that "
                             f"year; the $500 credit for other dependents may apply instead."))
    if custody_months is not None:
        out.append(Nudge("monthly", "residency",
                         "Where your child sleeps each night decides your filing status and "
                         "credits. Keep a monthly record; a person at the firm can explain "
                         "the rule."))
    if age is not None and age >= 73:
        out.append(Nudge(f"{nxt}-10-01", "RMD",
                         f"Your required minimum distribution for {nxt} is due by "
                         f"31 December {nxt}."))
    if ira_withheld and total_tax == 0:
        out.append(Nudge(f"{nxt}-10-01", "withholding",
                         f"${ira_withheld:,} was withheld from your IRA and your {year} tax was "
                         f"$0, so it all came back as a refund. Form W-4R lets you choose a "
                         f"different rate. Whether to change it is your decision; a person at "
                         f"the firm can talk it through."))
    return out
