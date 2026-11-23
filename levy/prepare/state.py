"""Indiana IT-40 from a federal TY2026 return (core lines).

County rates: Indiana DOR Departmental Notice #1 Effective Oct. 1, 2026
(R47 / 10-26). Reciprocal states for wages only: KY, MI, OH, PA, WI
(45 IAC 3.1-1-115; Indiana DOR IB #28).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List

from ..core.money import D, ZERO, whole_dollars
from ..individual.facts import Household
from ..core.models import FilingStatus as FS
from .engine2026 import Return

RATE_2026 = D("0.0295")
EXEMPTION = D(1000)
CHILD_ADDITIONAL = D(1500)
# Schedule 2 line 2, homeowner's residential property tax deduction: the
# lesser of $2,500 ($1,250 MFS) or Indiana property tax paid on the
# principal residence (in.gov/dor deductions; IT-40 Schedule 2).
HOMEOWNER_CAP = D(2500)
HOMEOWNER_CAP_MFS = D(1250)
# County rates entered from DN #1 Eff. Oct 1, 2026 (same as Jan 1 for Hamilton).
COUNTY_RATES = {"Hamilton": D("0.011")}
RECIPROCAL = ("KY", "MI", "OH", "PA", "WI")


@dataclass
class StateReturn:
    form: str
    jurisdiction: str
    lines: Dict[str, Decimal] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)


def indiana_it40(fed: Return, household: Household, county: str,
                 state_withholding: Decimal = ZERO,
                 local_withholding: Decimal = ZERO,
                 add_backs: Decimal = ZERO,
                 deductions: Decimal = ZERO) -> StateReturn:
    if county not in COUNTY_RATES:
        raise ValueError(f"county rate not entered for {county}; "
                         "enter from DN #1 before computing")
    agi = fed.lines["11 AGI"]
    n_dep = len(household.dependents)
    spouse = 1 if household.spouse_age is not None else 0
    # additional dependent exemption: qualifying dependent children
    n_add = sum(1 for d in household.dependents if d.age_at_year_end < 19)
    exemptions = (EXEMPTION * (1 + spouse + n_dep)
                  + CHILD_ADDITIONAL * n_add)
    # Schedule 2: homeowner's residential property tax deduction. The
    # household's itemized real estate tax is on the principal residence
    # (rental property tax is on Schedule E).
    cap = HOMEOWNER_CAP_MFS if household.filing_status == FS.MFS \
        else HOMEOWNER_CAP
    homeowner = min(cap, D(household.itemized.real_estate_tax)) \
        if household.itemized else ZERO
    schedule2 = whole_dollars(homeowner) + deductions
    line7 = max(ZERO, whole_dollars(agi + add_backs - schedule2
                                    - exemptions))
    state_tax = whole_dollars(line7 * RATE_2026)
    county_tax = whole_dollars(line7 * COUNTY_RATES[county])
    total = state_tax + county_tax
    paid = whole_dollars(state_withholding + local_withholding)
    out = StateReturn("IT-40", "IN", {
        "federal_agi": whole_dollars(agi),
        "schedule2_homeowner": whole_dollars(homeowner),
        "exemptions": exemptions,
        "indiana_agi": line7,
        "state_tax": state_tax,
        "county_tax": county_tax,
        "total_tax": total,
        "withholding": paid,
        "refund": max(ZERO, paid - total),
        "amount_owed": max(ZERO, total - paid),
    }, notes=[f"county={county} rate={COUNTY_RATES[county]}",
              f"reciprocal_states={','.join(RECIPROCAL)}"])
    return out


WAGE_TYPES = {"wages"}


def indiana_form_choice(residence_jan1: str, full_year: bool,
                        indiana_income_types: set) -> tuple:
    """Recommend IT-40, IT-40PNR or IT-40RNR from residency and the kinds
    of Indiana-source income. Returns (form, note). Recommends only; a
    person confirms the residency facts before anything is prepared.

    - Indiana resident all year: IT-40.
    - Full-year resident of a reciprocal state (KY, MI, OH, PA, WI) whose
      only Indiana income is wages: IT-40RNR (reciprocity covers wages,
      salaries, tips and commissions).
    - Otherwise (part-year, or other Indiana-source income): IT-40PNR.
    """
    st = residence_jan1.upper()
    kinds = {k.lower() for k in indiana_income_types}
    if st == "IN" and full_year:
        return "IT-40", "full-year Indiana resident"
    if st in RECIPROCAL and full_year and kinds and kinds <= WAGE_TYPES:
        return "IT-40RNR", (f"{st} is a reciprocal state; Indiana income "
                            "is wages only")
    if st in RECIPROCAL and full_year:
        other = sorted(kinds - WAGE_TYPES)
        return "IT-40PNR", (f"reciprocity covers wages only; other Indiana "
                            f"income: {', '.join(other)}")
    return "IT-40PNR", "part-year or nonreciprocal nonresident"
