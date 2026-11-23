"""CP2000 reconciliation: each information return on the notice, against the return and the file.

Rules, in order; the first that applies decides the proposed position, which a person
confirms. Each rule names its authority and the exhibit that proves it.
  DUP   a corrected form supersedes the original for the same payer, recipient and box
  REP   the amount is already on the return (line and source recorded)
  REC   a state refund for a year in which the standard deduction was taken (Pub. 525)
  QTP   a 529 distribution not more than qualified expenses (IRC 529(c)(3)(B)(ii); K-12 tuition via 529(c)(7))
  OMIT  none of the above: the item was left off; agree
"""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional


@dataclass(frozen=True)
class InfoReturn:
    iid: str
    form: str            # 1099-INT, 1099-DIV, 1099-G, 1099-Q, 1099-MISC
    payer: str
    recipient: str
    box: str
    amount: Decimal
    corrected: bool = False
    note: str = ""


@dataclass
class FileFacts:
    on_return: Dict[str, Decimal]                 # (payer|box) -> amount reported, by source
    prior_year_standard_deduction: bool
    qualified_expenses: Dict[str, Decimal]        # payer -> qualified expenses paid
    corrected_forms: List[InfoReturn] = field(default_factory=list)
    # Chapter 63: payer|box -> basis used on Form 8949 where the broker's
    # basis was replaced (code B), e.g. RSU shares taxed as wages at vest
    basis_adjusted: Dict[str, Decimal] = field(default_factory=dict)


@dataclass
class Position:
    iid: str
    rule: str
    agree: bool
    reason: str
    exhibits: List[str]


def key(r: InfoReturn) -> str:
    return f"{r.payer}|{r.box}"


def reconcile(items: List[InfoReturn], ff: FileFacts,
              exhibits: Dict[str, str]) -> List[Position]:
    out = []
    corrected = {key(c): c for c in ff.corrected_forms}
    for r in items:
        k = key(r)
        if not r.corrected and k in corrected and corrected[k].amount == r.amount \
                and ff.on_return.get(k) == r.amount:
            out.append(Position(r.iid, "DUP", False, "original form superseded by a "
                       "corrected form for the same payer and box; the corrected amount "
                       "is on the return", [exhibits["DUP"], exhibits["RETURN"]]))
        elif ff.on_return.get(k) == r.amount:
            out.append(Position(r.iid, "REP", False, "already reported on the return",
                                [exhibits["RETURN"]]))
        elif r.form == "1099-B" and k in ff.basis_adjusted:
            out.append(Position(r.iid, "BAS", False, "proceeds are on Form 8949; "
                       "the broker's basis was replaced with code B by the value "
                       "already taxed as wages (Treas. Reg. 1.83-4(b))",
                       [exhibits.get("VEST", ""), exhibits["RETURN"]]))
        elif r.form == "1099-G" and ff.prior_year_standard_deduction:
            out.append(Position(r.iid, "REC", False, "state refund for a year in which "
                       "the standard deduction was taken is not income (Pub. 525)",
                       [exhibits["PRIOR"]]))
        elif r.form == "1099-Q" and ff.qualified_expenses.get(r.payer, Decimal(0)) >= r.amount:
            out.append(Position(r.iid, "QTP", False, "distribution not more than "
                       "qualified expenses; no earnings are taxable",
                       [exhibits["QTP"]]))
        else:
            out.append(Position(r.iid, "OMIT", True, "not on the return; agree",
                                [exhibits.get(r.iid, "")] if exhibits.get(r.iid) else []))
    return out
