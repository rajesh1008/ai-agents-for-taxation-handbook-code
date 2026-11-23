"""Independent oracle for Chapter 39: PolicyEngine-US (open source).

Runs in its own virtual environment (pip install policyengine-us; we
used 2.152.15) so the book's code does not depend on it:
  python pe_oracle.py cases.json pe_oracle_ty2025.json
The output is pinned in pe_oracle_ty2025.json. Cases are synthetic.
"""
import json
import sys

from policyengine_us import Simulation

Y = "2025"
FSMAP = {"single": "SINGLE", "married_filing_jointly": "JOINT",
         "head_of_household": "HEAD_OF_HOUSEHOLD",
         "married_filing_separately": "SEPARATE",
         "qualifying_surviving_spouse": "SURVIVING_SPOUSE"}
VARS = ["adjusted_gross_income", "standard_deduction",
        "taxable_income", "income_tax_before_credits",
        "non_refundable_ctc",
        "income_tax_capped_non_refundable_credits",
        "refundable_ctc", "ctc", "eitc"]


def total(rows, key):
    return sum(float(r[key]) for r in rows)


def situation(c):
    p = {"age": {Y: c["primary_age"]},
         "employment_income": {Y: total(c["w2s"], "wages")},
         "taxable_interest_income": {Y: total(c["interest"],
                                              "interest")},
         "qualified_dividend_income": {
             Y: total(c["dividends"], "qualified_dividends")},
         "non_qualified_dividend_income": {
             Y: total(c["dividends"], "ordinary_dividends")
             - total(c["dividends"], "qualified_dividends")}}
    people = {"p": p}
    adults = ["p"]
    if c.get("spouse_age"):
        people["s"] = {"age": {Y: c["spouse_age"]}}
        adults.append("s")
    deps = []
    for k, d in enumerate(c["dependents"]):
        n = f"d{k}"
        people[n] = {"age": {Y: d["age_at_year_end"]},
                     "is_tax_unit_dependent": {Y: True}}
        deps.append(n)
    everyone = adults + deps
    mus = {"m": {"members": adults}}
    mus.update({f"m{k}": {"members": [d]} for k, d in enumerate(deps)})
    return {"people": people,
            "tax_units": {"tu": {"members": everyone, "filing_status":
                                 {Y: FSMAP[c["filing_status"]]}}},
            "families": {"f": {"members": everyone}},
            "spm_units": {"s": {"members": everyone}},
            "households": {"h": {"members": everyone,
                                 "state_name": {Y: "TX"}}},
            "marital_units": mus}


def main(src, dst):
    out = {}
    for c in json.load(open(src)):
        sim = Simulation(situation=situation(c))
        out[c["case_id"]] = {v: float(sim.calculate(v, 2025)[0])
                             for v in VARS}
    json.dump({"oracle": "policyengine-us 2.152.15", "cases": out},
              open(dst, "w"), indent=0)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
