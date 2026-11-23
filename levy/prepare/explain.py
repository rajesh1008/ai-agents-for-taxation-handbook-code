"""Line explanations: model text checked against engine figures and citations."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Set

from ..bookkeeping.evidence import check_numbers, _norm
from ..individual.facts import Household
from .engine2026 import Return

# Citations the explainer may use for a TY2026 Form 1040 household return.
ALLOWED_CITES = {
    "IRC 1", "IRC 21", "IRC 24", "IRC 32", "IRC 63", "IRC 67", "IRC 68",
    "IRC 1411", "IRC 164", "IRC 170", "IRC 3101", "IRC 3402",
    "Rev. Proc. 2025-32", "Pub. L. 119-21", "Form 1040", "Form 2441",
    "Form 8949", "Schedule A", "Schedule D", "Schedule E", "Form 8582",
    "Form 8812", "Form 8959", "Form 8960", "Schedule 1", "Schedule 2",
    "Schedule 3", "IRS FS-2025-05",
}

# Form / schedule / year tokens that look like numbers to check_numbers.
IGNORE = (
    "2026", "2025", "2024", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9",
    "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21",
    "22", "24", "25", "27", "28", "33", "34", "37", "50", "35", "0.5",
    "2441", "8812", "8949", "8959", "8960", "8582", "1040", "5695",
    "-2",  # Form W-2
    "8960", "8959", "3101", "1411", "8812", "5695", "8582",
)


@dataclass
class Explanation:
    line: str
    text: str
    citations: List[str] = field(default_factory=list)
    issues: List[str] = field(default_factory=list)


def _allowed_figures(ret: Return) -> Set[str]:
    raw: Set[str] = set()
    for v in ret.lines.values():
        raw.add(f"{v:,}")
        raw.add(str(v))
        if v == v.to_integral_value():
            raw.add(f"{int(v):,}")
            raw.add(str(int(v)))
    for t in ret.trace:
        if not isinstance(t, dict):
            continue
        for v in t.values():
            if isinstance(v, dict):
                for vv in v.values():
                    raw.add(str(vv))
            else:
                raw.add(str(v))
    out: Set[str] = set()
    for s in raw:
        out.add(s)
        n = _norm(s.lstrip("$"))
        if n:
            out.add(n)
    return out


def check_explanation(text: str, citations: List[str], ret: Return,
                      ignore: tuple = IGNORE) -> List[str]:
    """Return issues: unknown figures or citations not on the allow-list."""
    issues = []
    ign = set(ignore)
    for i in list(ign):          # Decimal.normalize turns 8960 into 8.96E+3
        n = _norm(str(i))
        if n:
            ign.add(n)
    for bad in check_numbers(text, _allowed_figures(ret), ignore=tuple(ign)):
        issues.append(f"figure {bad}")
    for c in citations:
        if c not in ALLOWED_CITES:
            issues.append(f"citation {c}")
    return issues


def explain_return(ret: Return, household: Household) -> List[Explanation]:
    """Deterministic template explanations (no model). Used as the default
    and as the checker target for a model explainer experiment."""
    L = ret.lines
    out = []
    templates = [
        ("1a wages",
         f"Wages of ${L['1a wages']:,} are the sum of Form W-2 box 1 "
         f"amounts for the household.",
         ["Form 1040"]),
        ("11 AGI",
         f"Adjusted gross income is ${L['11 AGI']:,} (total income with "
         f"no adjustments in scope).",
         ["Form 1040", "Schedule 1"]),
        ("12 deduction",
         f"The greater of the standard deduction or Schedule A is "
         f"${L['12 deduction']:,}.",
         ["IRC 63", "Schedule A", "Rev. Proc. 2025-32"]),
        ("16 tax",
         f"Tax on taxable income ${L['15 taxable income']:,} is "
         f"${L['16 tax']:,} under the Qualified Dividends and Capital "
         f"Gain Tax Worksheet where applicable.",
         ["IRC 1", "Rev. Proc. 2025-32", "Form 1040"]),
        ("Sch 3 line 2 dependent care",
         f"The Form 2441 credit is ${L['Sch 3 line 2 dependent care']:,}.",
         ["IRC 21", "Form 2441"]),
        ("19 CTC/ODC",
         f"Child tax credit and credit for other dependents total "
         f"${L['19 CTC/ODC']:,}.",
         ["IRC 24", "Form 8812", "Pub. L. 119-21"]),
        ("24 total tax",
         f"Total tax is ${L['24 total tax']:,} after credits and "
         f"Additional Medicare Tax and NIIT.",
         ["Form 1040", "Form 8959", "Form 8960", "IRC 1411"]),
        ("37 amount you owe",
         f"Amount owed is ${L['37 amount you owe']:,}; overpayment is "
         f"${L['34 overpaid']:,}.",
         ["Form 1040"]),
    ]
    for line, text, cites in templates:
        e = Explanation(line, text, cites)
        e.issues = check_explanation(text, cites, ret)
        out.append(e)
    return out
