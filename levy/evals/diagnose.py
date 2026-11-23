"""Classify why a draft is wrong. The categories are the ones Chapter 2 reads off the traces.
A draft can carry several labels; the first divergence in dependency order is the root cause."""
from __future__ import annotations
from decimal import Decimal
from typing import Dict, List, Optional
from ..core.models import TaxpayerCase
from ..core.money import whole_dollars, D
from ..rules.ty2025 import rate_schedule_tax, STANDARD_DEDUCTION, TAX_TABLE_LIMIT

ORDER = ["wages", "taxable_interest", "ordinary_dividends", "qualified_dividends", "total_income", "agi",
         "standard_deduction", "taxable_income", "tax", "ctc_odc_nonrefundable", "total_tax", "withholding",
         "actc_refundable", "total_payments", "refund", "amount_owed"]
PRE_2025_ACT_STD = {"single": 15000, "married_filing_separately": 15000, "married_filing_jointly": 30000,
                    "qualifying_surviving_spouse": 30000, "head_of_household": 22500}  # Rev. Proc. 2024-40 originals
TY2024_STD = {"single": 14600, "married_filing_separately": 14600, "married_filing_jointly": 29200,
              "qualifying_surviving_spouse": 29200, "head_of_household": 21900}  # Rev. Proc. 2023-34
TY2023_STD = {"single": 13850, "married_filing_separately": 13850, "married_filing_jointly": 27700,
              "qualifying_surviving_spouse": 27700, "head_of_household": 20800}  # Rev. Proc. 2022-38


def diagnose(case: TaxpayerCase, pred: Optional[Dict[str, int]], gold: Dict[str, int]) -> List[str]:
    if pred is None:
        return ["parse_failure"]
    labels: List[str] = []
    st = case.filing_status.value
    if pred["standard_deduction"] != gold["standard_deduction"]:
        if pred["standard_deduction"] == TY2024_STD[st]:
            labels.append("stale_std_ty2024")
        elif pred["standard_deduction"] == TY2023_STD[st]:
            labels.append("stale_std_ty2023")
        elif pred["standard_deduction"] in (15000, 15750, 14600) and st != "single" and st != "married_filing_separately":
            labels.append("std_wrong_filing_status")
        elif pred["standard_deduction"] == PRE_2025_ACT_STD[st]:
            labels.append("stale_std_pre_obbba")
        else:
            labels.append("wrong_standard_deduction")
    if pred["total_income"] - gold["total_income"] == gold["qualified_dividends"] != 0:
        labels.append("double_counted_qualified_dividends")
    if pred["wages"] != gold["wages"] or pred["taxable_interest"] != gold["taxable_interest"]:
        labels.append("transcription_or_rounding")
    if pred["taxable_income"] == gold["taxable_income"] and pred["tax"] != gold["tax"]:
        ti = D(gold["taxable_income"])
        sched = int(whole_dollars(rate_schedule_tax(ti, case.filing_status)))
        if gold["qualified_dividends"] > 0:
            labels.append("qualified_dividend_worksheet")
        elif ti < TAX_TABLE_LIMIT and pred["tax"] == sched:
            labels.append("tax_table_misuse")
        elif abs(pred["tax"] - gold["tax"]) <= 5:
            labels.append("tax_rounding_small")
        else:
            labels.append("bracket_arithmetic")
    gc, pc = gold["ctc_odc_nonrefundable"] + gold["actc_refundable"], pred["ctc_odc_nonrefundable"] + pred["actc_refundable"]
    if pc != gc:
        kids = sum(1 for d in case.dependents if d.is_ctc_qualifying_child())
        if kids and pc in (2000 * kids, 2000 * kids + 0):
            labels.append("stale_child_tax_credit")
        elif gold["agi"] > 200000:
            labels.append("ctc_phaseout")
        elif any(not d.is_ctc_qualifying_child() for d in case.dependents) and pc != gc:
            labels.append("dependent_eligibility")
        else:
            labels.append("ctc_actc_split")
    elif pred["actc_refundable"] != gold["actc_refundable"]:
        labels.append("ctc_actc_split")
    if not labels:
        first = next((f for f in ORDER if pred[f] != gold[f]), None)
        if first:
            labels.append("downstream_arithmetic:" + first)
    return labels
