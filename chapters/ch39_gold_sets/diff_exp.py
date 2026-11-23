"""Experiment 1 (Chapter 39): two implementations on the rules' edges.

A candidate gold value is accepted only when two independently written
implementations agree: ty2025.compute (Part I) and the fact-graph rule
pack (Chapter 18). Chapter 18 compared them on Ashgrove-51 and found
them in agreement. Here they meet the 185 boundary cases from synth.py.
Every disagreement goes to a CPA, never to a vote.
Run: python3 -m chapters.ch39_gold_sets.diff_exp [--oracle]
With --oracle it compares ty2025 with PolicyEngine-US instead
(pe_oracle.py), a third implementation written by other people.
"""
import json
import sys
from collections import Counter
from pathlib import Path

from levy.core.models import TaxpayerCase
from levy.rules import ty2025
from levy.rules.factgraph import Graph
from levy.rules.packs import get_pack
from chapters.ch18_rules_as_code.golden_ashgrove import FIELDS, values
from chapters.ch39_gold_sets import synth

HERE = Path(__file__).parent
DATA = HERE.parents[1] / "evals" / "datasets" / "ashgrove51"


def compare(cases):
    d = get_pack("us", 2025).build()
    out = []
    for inp in cases:
        a = ty2025.compute(TaxpayerCase.from_dict(inp)).as_fields()
        g = Graph(d, values(inp))
        for k, p in FIELDS.items():
            if k in ("taxable_interest", "ordinary_dividends"):
                continue
            r = g.get(p)
            b = int(r.value) if r.complete else None
            if b != a[k]:
                out.append({"case": inp["case_id"], "field": k,
                            "ty2025": a[k], "fact_graph": b})
    return out


def main():
    ag = [json.loads(p.read_text())["input"]
          for p in sorted(DATA.glob("AG-*.json"))]
    b = synth.boundary_cases()
    res = {"ashgrove51": {"cases": len(ag),
                          "coverage": synth.coverage(ag)["count"],
                          "edges": synth.edges(ag),
                          "disagreements": compare(ag)},
           "boundary": {"cases": len(b),
                        "coverage": synth.coverage(b)["count"],
                        "edges": synth.edges(b),
                        "disagreements": compare(b)}}
    t = synth.interior_cases() + synth.rounding_cases()
    res["targeted"] = {"cases": len(t), "coverage": synth.coverage(t)[
        "count"], "edges": synth.edges(t), "disagreements": compare(t)}
    (HERE / "diff_results.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, v["cases"], v["coverage"], v["edges"],
              len(v["disagreements"]))
        for x in v["disagreements"][:30]:
            print("  ", x)




# --- the independent oracle --------------------------------------------
PAIRS = {"agi": ("agi", "adjusted_gross_income"),
         "standard_deduction": ("standard_deduction",
                                "standard_deduction"),
         "taxable_income": ("taxable_income", "taxable_income"),
         "tax": ("tax", "income_tax_before_credits"),
         "ctc_nonrefundable": (
             "ctc_odc_nonrefundable",
             "income_tax_capped_non_refundable_credits"),
         "actc": ("actc_refundable", "refundable_ctc")}


def explain(field, ours, theirs, a, tax_gap):
    """Why two figures may differ while both follow a defensible rule.
    Returns a reason or None (unexplained: goes to a CPA)."""
    gap = abs(ours - theirs)
    if field in ("agi", "taxable_income") and gap < 1:
        return "whole-dollar rounding"
    if field == "tax":
        if a["taxable_income"] < 100000 and gap <= 0.5 + 0.37 * 25:
            return "Tax Table midpoint"
        if gap <= 0.5:
            return "whole-dollar rounding"
    if field in ("ctc_nonrefundable", "actc") and gap <= tax_gap + 0.5:
        return "follows the tax difference"
    return None


def oracle(cases, pe):
    rows = []
    for inp in cases:
        a = ty2025.compute(TaxpayerCase.from_dict(inp)).as_fields()
        p = pe[inp["case_id"]]
        tax_gap = abs(a["tax"] - p["income_tax_before_credits"])
        for f, (x, y) in PAIRS.items():
            if abs(a[x] - p[y]) >= 0.005:
                rows.append({"case": inp["case_id"], "field": f,
                             "ours": a[x], "oracle": round(p[y], 2),
                             "reason": explain(f, a[x], p[y], a,
                                               tax_gap)})
    return rows


def oracle_main():
    pe = json.loads((HERE / "pe_oracle_ty2025.json").read_text())
    cases = json.loads((HERE / "oracle_cases.json").read_text())
    out = {"oracle": pe["oracle"]}
    for name, pre in (("ashgrove51", "AG-"), ("boundary", "B-")):
        cs = [c for c in cases if c["case_id"].startswith(pre)]
        rows = oracle(cs, pe["cases"])
        out[name] = {
            "cases": len(cs),
            "cases_differing": len({r["case"] for r in rows}),
            "by_field": dict(Counter(r["field"] for r in rows)),
            "by_reason": dict(Counter(str(r["reason"]) for r in rows)),
            "unexplained": [r for r in rows if r["reason"] is None],
            "max_tax_gap": max([abs(r["ours"] - r["oracle"])
                                for r in rows if r["field"] == "tax"],
                               default=0)}
    (HERE / "oracle_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    oracle_main() if "--oracle" in sys.argv else main()
