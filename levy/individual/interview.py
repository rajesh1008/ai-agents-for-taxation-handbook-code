"""What to ask before computing: fact gaps found from the documents a household sends.

This is the part of a DIY interview that matters most and that a chatbot skips: each
rule names a document pattern, the fact it implies is missing, and the question to ask.
Questions are DRAFT effects; a person (or the client) answers them with evidence.
"""
from dataclasses import dataclass
from typing import List

from .facts import Household


@dataclass(frozen=True)
class Gap:
    fact: str
    question: str
    blocks: str          # which line or form cannot be computed without it


def gaps(h: Household, have_prior_year_return: bool = False,
         county_on_jan1: str = "") -> List[Gap]:
    out = []
    rsu_w2 = any("RSU" in w.box14 for w in h.w2s)
    zero_basis = [s for s in h.sales if s.form == "1099-B" and (s.reported_basis in (None, 0))]
    if zero_basis and not h.vests:
        out.append(Gap("RSU vest records", "Please send the supplemental statement showing shares "
                       "and value at each vest date" + (" (W-2 box 14 shows RSU income)" if rsu_w2 else ""),
                       "Form 8949 basis; line 7"))
    vest_keys = {(v.grant, v.vest_date) for v in h.vests}
    for s in zero_basis:
        if s.description.startswith("RSU"):
            grant = s.description.split()[1]
            if h.vests and (grant, s.acquired) not in vest_keys:
                out.append(Gap(f"vest record {grant} {s.acquired}", f"Which vest did the sale of "
                               f"{s.description} on {s.sold} come from?", "Form 8949"))
    recs = {(r.description, r.acquired) for r in h.basis_records}
    for s in h.sales:
        if s.form == "1099-DA" and (s.description, s.acquired) not in recs:
            out.append(Gap(f"basis of {s.description}", f"What did you pay for the {s.description} sold on "
                           f"{s.sold}, and when? Please send the exchange's trade history.",
                           "Form 8949 (1099-DA reports proceeds only for 2025)"))
    for r in h.rentals:
        if not have_prior_year_return:
            out.append(Gap(f"{r.address} history", "Please send the prior-year return or depreciation "
                           "schedule: land allocation, accumulated depreciation and any suspended "
                           "passive losses", "Schedule E depreciation; Form 8582"))
    for d in h.dependents:
        if d.age_at_year_end in (16, 17):
            out.append(Gap(f"{d.first_name} date of birth", f"What is {d.first_name}'s exact date of birth? "
                           "(Under 17 at 31 Dec decides $2,200 vs $500)", "Schedule 8812"))
    if h.heat_pump_cost and not h.heat_pump_qmid:
        out.append(Gap("heat pump QMID", "Please send the installer's invoice showing the manufacturer's "
                       "QMID and the date the heat pump was placed in service", "Form 5695"))
    if h.qualified_529_distribution and not h.qualified_529_expenses:
        out.append(Gap("529 expenses", "What were the 529 withdrawals used for, and how much?",
                       "Form 1099-Q treatment"))
    if h.care_expenses:
        out.append(Gap("care provider", "Name, address and TIN of the care provider", "Form 2441"))
    if not county_on_jan1:
        out.append(Gap("county on 1 January", "Which Indiana county did you live in on 1 January 2025?",
                       "Indiana county tax"))
    return out
