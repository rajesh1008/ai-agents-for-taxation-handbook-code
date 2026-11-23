"""Chapter 1 lab: check claims on an AI-drafted return against TY2025 rules.

Not a tax engine. A reviewer's aid that turns three of the Carter
errors into code: a non-existent deduction, a stale or wrong child
credit, and itemizing below the standard deduction.
"""
from dataclasses import dataclass
from datetime import date
from typing import List

CTC_2025 = 2200          # per qualifying child (IRS Child Tax Credit page)
ODC_2025 = 500           # credit for other dependents
STD_2025 = {"single": 15750, "mfj": 31500, "hoh": 23625}

# Deductions an AI draft might invent for a W-2 employee in 2025.
# TCJA suspended miscellaneous itemized deductions for 2018-2025.
NOT_ALLOWED_2025 = {
    "employee_home_office": "Unreimbursed employee expense; "
    "miscellaneous itemized deductions suspended 2018-2025",
    "employee_mileage": "Unreimbursed employee expense; suspended",
    "tax_prep_fees_itemized": "Miscellaneous itemized; suspended",
}


@dataclass
class Child:
    name: str
    born: date


@dataclass
class Finding:
    severity: str   # "error" or "warning"
    item: str
    message: str


def age_at_year_end(born: date, year: int = 2025) -> int:
    end = date(year, 12, 31)
    had_birthday = (end.month, end.day) >= (born.month, born.day)
    return end.year - born.year - (0 if had_birthday else 1)


def expected_child_credits(children: List[Child]) -> int:
    total = 0
    for c in children:
        total += CTC_2025 if age_at_year_end(c.born) < 17 else ODC_2025
    return total


def check(draft: dict, children: List[Child], status: str,
          is_w2_employee_only: bool) -> List[Finding]:
    out: List[Finding] = []
    for item, amount in draft.get("itemized", {}).items():
        if item in NOT_ALLOWED_2025 and is_w2_employee_only:
            out.append(Finding("error", item,
                f"${amount:,} claimed: {NOT_ALLOWED_2025[item]}"))
    want = expected_child_credits(children)
    got = draft.get("child_credits", 0)
    if got != want:
        stale = got == 2000 * len(children)
        out.append(Finding("error", "child_credits",
            f"claimed ${got:,}, expected ${want:,}"
            + (" (looks like pre-2025 $2,000 amount)" if stale else "")))
    allowed = {k: v for k, v in draft.get("itemized", {}).items()
               if k not in NOT_ALLOWED_2025}
    if draft.get("itemizes") and sum(allowed.values()) < STD_2025[status]:
        out.append(Finding("error", "itemizing",
            f"allowed itemized ${sum(allowed.values()):,} < standard "
            f"${STD_2025[status]:,}"))
    return out


if __name__ == "__main__":
    kids = [Child("Noah", date(2008, 11, 3)),
            Child("Lily", date(2013, 4, 19)),
            Child("Sam", date(2018, 8, 30))]
    draft = {"itemizes": True, "child_credits": 6000,
             "itemized": {"employee_home_office": 6140,
                          "mortgage_interest": 14210,
                          "state_local_taxes": 9870,
                          "charity": 2300}}
    for f in check(draft, kids, "mfj", is_w2_employee_only=True):
        print(f"{f.severity.upper():7} {f.item:22} {f.message}")
