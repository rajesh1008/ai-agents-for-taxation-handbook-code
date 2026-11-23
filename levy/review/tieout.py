"""Tick-and-tie checks: the return against its source documents and itself.

These checks foot the form and tie lines to document totals. They never
compute tax from facts (that is the preparation engine's job), so a wrong
line 16 that is internally consistent passes here by design.
"""
from __future__ import annotations
from decimal import Decimal
from typing import Dict, List

from ..core.money import D, ZERO, whole_dollars
from ..prepare.engine2026 import care_rate, SALT_CAP, CHARITY_FLOOR_RATE
from .diagnostics import Flag, Severity


def _g(lines, k):
    return lines.get(k, ZERO)


def tie_out(lines: Dict[str, Decimal], docs: dict) -> List[Flag]:
    """docs keys: w2_box1, w2_box2, interest, div_ordinary, div_qualified,
    ctc_children, other_dependents, care_expenses, care_persons, joint,
    real_estate_tax, state_local_income_tax, mortgage_interest,
    charity_cash."""
    f: List[Flag] = []
    B, W = Severity.BLOCK, Severity.WARN

    def tie(code, line, expected, sev=B):
        got = _g(lines, line)
        if got != whole_dollars(D(expected)):
            f.append(Flag(code, sev, f"{line} is {got}; "
                          f"documents total "
                          f"{whole_dollars(D(expected))}",
                          line, got))

    tie("W2_TIE", "1a wages", docs["w2_box1"])
    tie("WH_TIE", "25a W-2 withholding", docs["w2_box2"])
    tie("INT_TIE", "2b taxable interest", docs["interest"])
    tie("DIV_TIE", "3b ordinary dividends", docs["div_ordinary"])
    tie("QDIV_TIE", "3a qualified dividends", docs["div_qualified"])
    if _g(lines, "3a qualified dividends") > _g(lines, "3b ordinary dividends"):
        f.append(Flag("QUAL_GT_ORD", B, "qualified dividends exceed "
                      "ordinary dividends", "3a qualified dividends"))
    # footing
    foot = [("9 total income", ["1a wages", "2b taxable interest",
                                "3b ordinary dividends",
                                "7 capital gain or (loss)",
                                "Sch 1 line 5 rental"], []),
            ("15 taxable income", ["11 AGI"], ["12 deduction"]),
            ("22 tax after credits", ["16 tax"],
             ["Sch 3 line 2 dependent care", "19 CTC/ODC",
              "Sch 3 line 5b energy"]),
            ("24 total tax", ["22 tax after credits",
                              "Sch 2 line 11 additional Medicare (8959)",
                              "Sch 2 line 12 NIIT (8960)"], []),
            ("33 total payments", ["25a W-2 withholding",
                                   "25c other withholding (8959)",
                                   "27 earned income credit",
                                   "28 additional child tax credit"], [])]
    for total, plus, minus in foot:
        exp = sum((_g(lines, k) for k in plus), ZERO) - \
            sum((_g(lines, k) for k in minus), ZERO)
        if total == "15 taxable income":
            exp = max(ZERO, exp)
        if _g(lines, total) != exp:
            f.append(Flag("FOOT", B, f"{total} is {_g(lines, total)}; "
                          f"components give {exp}", total, _g(lines, total)))
    # credit ceilings from document facts
    cap = D(2200) * docs["ctc_children"] + D(500) * docs["other_dependents"]
    if _g(lines, "19 CTC/ODC") > cap:
        f.append(Flag("CTC_AGES", B, f"CTC/ODC {_g(lines, '19 CTC/ODC')} "
                      f"exceeds {cap} for the dependents' ages",
                      "19 CTC/ODC"))
    if _g(lines, "Sch 3 line 5b energy") > 0:
        f.append(Flag("ENERGY_2026", B, "25C/25D terminated after 31 Dec "
                      "2025 (FS-2025-05)", "Sch 3 line 5b energy"))
    limit = D(3000) if docs["care_persons"] == 1 else D(6000)
    rate = care_rate(_g(lines, "11 AGI"), docs["joint"])
    care_max = whole_dollars(min(D(docs["care_expenses"]), limit) * rate)
    if _g(lines, "Sch 3 line 2 dependent care") > care_max:
        f.append(Flag("CARE_RATE", B, f"dependent care credit exceeds "
                      f"{care_max} at rate {rate}",
                      "Sch 3 line 2 dependent care"))
    # Schedule A ceiling: SALT cap, mortgage, charity after the floor
    agi = _g(lines, "11 AGI")
    salt = min(D(docs["real_estate_tax"]) + D(docs["state_local_income_tax"]),
               SALT_CAP)
    charity = max(ZERO, D(docs["charity_cash"]) - agi * CHARITY_FLOOR_RATE)
    ceiling = whole_dollars(salt + D(docs["mortgage_interest"]) + charity)
    if _g(lines, "Sch A total") > ceiling + 1:
        f.append(Flag("SCH_A_CEILING", W, f"Schedule A "
                      f"{_g(lines, 'Sch A total')} exceeds {ceiling} from "
                      f"the documents", "Sch A total"))
    # effective-rate sanity on line 16 (wide band only)
    ti = _g(lines, "15 taxable income")
    if ti > 0 and not (D("0.10") * ti * D("0.5") <= _g(lines, "16 tax")
                       <= D("0.37") * ti):
        f.append(Flag("TAX_BAND", W, "line 16 outside a plausible band",
                      "16 tax"))
    return f
