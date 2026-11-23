"""Experiment 4: next year's plan for the Carters.

Three questions for TY2027, with Rev. Proc. 2026-35's parameters
(levy.planning.project2027):
  1. What does 2027 look like if income repeats 2026? (illustrative:
     same wages, dividends and rental; RSU shares sold at vest)
  2. Give the $12,000 DAF gift every year, or $24,000 every other year?
  3. How much extra withholding avoids a TY2027 penalty for certain?
Writes plan_results.json.
Run: python3 -m chapters.ch63_workshop_household.plan_exp
"""
import json
from decimal import Decimal, ROUND_CEILING
from pathlib import Path

from levy.core.money import D
from levy.planning.project2027 import Inputs, project, SOURCE
from levy.planning.estimates import required_annual_payment

HERE = Path(__file__).parent
TAX_2026, AGI_2026, WH_2026 = D(55750), D(353183), D(43550)
# Rental 2027: 2026 rents and expenses; building 7,709 plus the furnace's
# first full year (6,400 / 27.5 = 233); no suspended loss left.
RENTAL_2027 = D(26800) - D(14200) - D(7709) - D(233)
BASE = dict(wages=D(342000), medicare_wages=D(365500), interest=D(310),
            ordinary_dividends=D(3120), qualified_dividends=D(2680),
            st_gain=D(0), lt_gain=D(0), rental=RENTAL_2027,
            mortgage_interest=D(9100), salt=D(19840), ctc_children=2,
            other_dependents=1, care_credit=D(600), nii_extra=RENTAL_2027)
CASH = D(1450)


def run():
    out = {"source": SOURCE, "rental_2027": str(RENTAL_2027)}
    scen = {}
    for name, daf in [("no DAF gift", 0), ("12,000 DAF", 12000),
                      ("24,000 DAF", 24000)]:
        r = project(Inputs(charity=CASH + daf, **BASE))
        scen[name] = {k: str(v) for k, v in r.items()}
    out["projection"] = scen
    t = {k: D(v["total_tax"]) for k, v in scen.items()}
    every = 2 * t["12,000 DAF"]
    alt = t["24,000 DAF"] + t["no DAF gift"]
    out["bunching"] = {"every_year_2y": str(every),
                       "alternate_2y": str(alt),
                       "saving_2y": str(every - alt)}
    proj = t["12,000 DAF"]
    req = required_annual_payment(proj, TAX_2026, AGI_2026)
    certain = (D("1.10") * TAX_2026).quantize(D("0.01"))
    out["withholding"] = {
        "projected_tax": str(proj),
        "ninety_pct_projected": str(req.current_90),
        "prior_110": str(certain),
        "withholding_at_2026_levels": str(WH_2026),
        "gap_to_90pct": str(req.current_90 - WH_2026),
        "gap_to_110pct": str(certain - WH_2026),
        "per_biweekly_90": str(((req.current_90 - WH_2026) / 26)
                               .quantize(D(1), ROUND_CEILING)),
        "per_biweekly_110": str(((certain - WH_2026) / 26)
                                .quantize(D(1), ROUND_CEILING))}
    (HERE / "plan_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
