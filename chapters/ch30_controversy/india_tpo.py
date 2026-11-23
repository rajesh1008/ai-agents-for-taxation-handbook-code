"""Northbridge India, AY 2025-26 (FY 2024-25): reply to the TPO's show-cause notice (synthetic).

The return was selected for scrutiny and the international transactions referred to the
Transfer Pricing Officer. Because of the reference, the assessment time limit is extended by
12 months: 31 March 2027 + 12 months = 31 March 2028 (s.153(1), AY 2022-23 onwards, and its
note; Income Tax Department limitation table). The TPO's order is due at least sixty days
before that limit (s.92CA(3A)). The TPO's notice of 31 May 2027 proposes to reject one
accepted comparable and add two of his own. Ranges and adjustments use Rule 10CA of the
Income-tax Rules, 1962 (35th to 65th percentile, six or more comparables), as Chapter 12
implemented it in levy.corporate.tp; FY 2024-25 is under the 1961 Act.

Run from code/:  python -m chapters.ch30_controversy.india_tpo
"""
from datetime import date
from decimal import Decimal

from levy.core.money import D
from levy.corporate.tp import india_range, adjustment

AY = "2025-26"
LIMIT = date(2028, 3, 31)
SCN_DATE = date(2027, 5, 31)
REPLY_BY = date(2027, 6, 16)            # as stated in the notice
TESTED_MARGIN = D("0.0910")            # operating profit / operating cost, FY 2024-25
COST_BASE = D(412000000)               # Rs 41.20 crore

# accepted comparables in the study: weighted margins (Rule 10CA(4): multiple-year data)
STUDY = {"C01": D("0.0742"), "C02": D("0.0815"), "C03": D("0.0868"), "C04": D("0.0896"),
         "C05": D("0.0931"), "C06": D("0.0977"), "C07": D("0.1032"), "C08": D("0.1105"),
         "C09": D("0.1190")}
TPO_REJECTS = ["C02"]                  # alleged related-party revenue over 25%
TPO_ADDS = {"N1": D("0.2140"), "N2": D("0.1890")}

FACTS = {
    "C02": ("Annual report FY 2024-25, note 38: related-party revenue 12.4% of revenue",
            "exhibit A-1"),
    "N1": ("Annual report FY 2024-25, segment note: 71% of revenue from licensed software "
           "products; engineering services 29%", "exhibit A-2"),
    "N2": ("Annual report FY 2024-25, directors' report: R&D expenditure 9.6% of revenue; "
           "owns 14 patents", "exhibit A-3"),
}


def scenario(rejects=(), adds=None):
    vals = [v for k, v in STUDY.items() if k not in rejects] + list((adds or {}).values())
    rng = india_range(vals)
    adj = adjustment(TESTED_MARGIN, rng, COST_BASE)
    return {"n": len(vals), "range": {k: str(v) for k, v in rng.items()},
            "in_range": adj["in range"], "adjustment": adj["adjustment"]}


def run(verbose=True):
    out = {"study": scenario(), "tpo": scenario(TPO_REJECTS, TPO_ADDS),
           "only_reject": scenario(TPO_REJECTS), "only_add": scenario((), TPO_ADDS)}
    if verbose:
        for k, v in out.items():
            print(k, v)
    return out


if __name__ == "__main__":
    run()
