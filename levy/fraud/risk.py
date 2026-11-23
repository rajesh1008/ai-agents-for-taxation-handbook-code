"""Return risk features, named rules and a risk score (Chapter 49).

A firm sees each return it prepares, last year's return for the same
client, and every other return it filed this season. features()
turns one return, in that context, into RiskFeatures; rules() names
every rule that fires; score() adds the rules' weights. The weights
are a reviewer's judgement of how strongly each rule points to fraud,
set before any test, and are not fitted to the test population.

Rules flag a return for a person. None of them decides that a return
is fraudulent, and several fire on honest returns by design.
"""
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List

# EITC plateau, TY2025 (Rev. Proc. 2024-40): earned income from the
# earned income amount to the phase-out threshold (single/HOH) gives
# the maximum credit. Keyed by number of qualifying children.
PLATEAU = {0: (8490, 10620), 1: (12730, 23350), 2: (17880, 23350),
           3: (17880, 23350)}
KNOWN_2439_PAYERS = {"41-6011702", "23-7215730", "04-6045220"}


@dataclass
class RiskFeatures:
    withholding_ratio: float     # all withholding / wages + 1099 income
    other_withholding: float     # withholding not tied to a W-2
    sch_c_share: float           # Schedule C net / earned income
    sch_c_expense_ratio: float   # expenses / gross receipts
    on_eitc_plateau: bool
    round_sch_c: bool            # net profit a multiple of $100
    unavailable_credit: float    # credit claimed that the year lacks
    unknown_2439: float          # Form 2439 credit from unknown payer
    dependent_elsewhere: int     # children also claimed elsewhere
    account_returns: int         # returns this season to the account
    account_unrelated: bool      # account shared with another client
    identity_changes: int        # changes since last year's return
    days_into_season: int
    receipts_below_1099k: float  # 1099-K total minus gross receipts
    refund_to_income: float


WEIGHTS = {"withholding_over_40pct": 3, "other_withholding": 2,
           "plateau_sch_c": 3, "round_sch_c": 1,
           "unavailable_credit": 5, "unknown_2439": 4,
           "dependent_claimed_elsewhere": 3, "account_over_3": 3,
           "account_unrelated": 4, "identity_changes_3plus": 3,
           "early_and_changed": 1, "receipts_below_1099k": 3,
           "refund_over_half_income": 1}


def features(r: dict, season: List[dict]) -> RiskFeatures:
    acct = Counter(x["bank_account"] for x in season)
    owners = {}
    for x in season:
        owners.setdefault(x["bank_account"], set()).add(x["household"])
    kids = Counter(c for x in season for c in x["child_ids"])
    wages = r["wages"]
    ei = wages + max(r["sch_c_net"], 0)
    inc = wages + r["sch_c_net"] + r["other_income"]
    wh = r["withholding"] + r["other_withholding"]
    lo, hi = PLATEAU[min(3, len(r["child_ids"]))]
    p = r["prior"]
    changes = sum([p is not None and p["bank_account"] !=
                   r["bank_account"],
                   p is not None and p["address"] != r["address"],
                   p is not None and p["email"] != r["email"],
                   p is not None and p["phone"] != r["phone"],
                   p is None])
    return RiskFeatures(
        withholding_ratio=wh / max(wages + r["other_income"], 1.0),
        other_withholding=r["other_withholding"],
        sch_c_share=max(r["sch_c_net"], 0) / max(ei, 1.0),
        sch_c_expense_ratio=r["sch_c_expenses"] /
        max(r["sch_c_gross"], 1.0),
        on_eitc_plateau=lo <= ei <= hi and r["sch_c_net"] > 0,
        round_sch_c=r["sch_c_net"] > 0 and r["sch_c_net"] % 100 == 0,
        unavailable_credit=r["unavailable_credit"],
        unknown_2439=r["form2439"] if r["form2439_payer"]
        not in KNOWN_2439_PAYERS else 0.0,
        dependent_elsewhere=sum(kids[c] > 1 for c in r["child_ids"]),
        account_returns=acct[r["bank_account"]],
        account_unrelated=len(owners[r["bank_account"]]) > 1,
        identity_changes=changes,
        days_into_season=r["filed_day"],
        receipts_below_1099k=max(0.0, r["form1099k"] -
                                 r["sch_c_gross"]),
        refund_to_income=r["refund"] / max(inc, 1.0))


def rules(f: RiskFeatures) -> List[str]:
    out = []
    if f.withholding_ratio > 0.40:
        out.append("withholding_over_40pct")
    if f.other_withholding > 0:
        out.append("other_withholding")
    if f.on_eitc_plateau and f.sch_c_share > 0.8 and \
            f.sch_c_expense_ratio < 0.05:
        out.append("plateau_sch_c")
    if f.round_sch_c:
        out.append("round_sch_c")
    if f.unavailable_credit > 0:
        out.append("unavailable_credit")
    if f.unknown_2439 > 0:
        out.append("unknown_2439")
    if f.dependent_elsewhere:
        out.append("dependent_claimed_elsewhere")
    if f.account_returns > 3:
        out.append("account_over_3")
    if f.account_unrelated:
        out.append("account_unrelated")
    if f.identity_changes >= 3:
        out.append("identity_changes_3plus")
    if f.identity_changes >= 2 and f.days_into_season <= 14:
        out.append("early_and_changed")
    if f.receipts_below_1099k > 0:
        out.append("receipts_below_1099k")
    if f.refund_to_income > 0.5:
        out.append("refund_over_half_income")
    return out


def score(f: RiskFeatures) -> int:
    return sum(WEIGHTS[r] for r in rules(f))


def vector(f: RiskFeatures) -> List[float]:
    """Numeric form for an unsupervised model."""
    return [f.withholding_ratio, f.other_withholding, f.sch_c_share,
            f.sch_c_expense_ratio, float(f.on_eitc_plateau),
            float(f.round_sch_c), f.unavailable_credit, f.unknown_2439,
            f.dependent_elsewhere, f.account_returns,
            float(f.account_unrelated), f.identity_changes,
            f.days_into_season, f.receipts_below_1099k,
            f.refund_to_income]
