"""Differential test: the fact-graph pack against ty2025.compute on Ashgrove-51.

Two implementations written from the same forms by different people; every
disagreement is a bug in one of them (or in the forms' reading).
Run from code/:  python -m chapters.ch18_rules_as_code.golden_ashgrove
"""
import json
from pathlib import Path

from levy.core.money import D, ZERO, whole_dollars
from levy.rules.factgraph import Graph
from levy.rules.packs import get_pack

DATA = Path(__file__).resolve().parents[2] / "evals" / "datasets" / "ashgrove51"
OUT = Path(__file__).with_name("golden_output.json")
STATUS = {"single": "single", "married_filing_jointly": "mfj",
          "married_filing_separately": "mfs", "head_of_household": "hoh",
          "qualifying_surviving_spouse": "qss"}
FIELDS = {"wages": "/line1z", "taxable_interest": "/taxableInterest",
          "ordinary_dividends": "/ordinaryDividends", "total_income": "/line9",
          "agi": "/line11a", "standard_deduction": "/line12e",
          "taxable_income": "/line15", "tax": "/line16"}


def values(inp: dict) -> dict:
    s = lambda xs, k: sum((D(x[k]) for x in xs), ZERO)
    boxes = sum(1 for a in (inp["primary_age"], inp.get("spouse_age") or 0) if a >= 65)
    boxes += int(inp["primary_blind"]) + int(inp["spouse_blind"])
    return {"/filingStatus": STATUS[inp["filing_status"]],
            "/w2Box1Total": s(inp["w2s"], "wages"), "/otherWages": ZERO,
            "/taxableInterest": s(inp["interest"], "interest"),
            "/ordinaryDividends": s(inp["dividends"], "ordinary_dividends"),
            "/qualifiedDividends": s(inp["dividends"], "qualified_dividends"),
            "/retirementIncome": ZERO, "/capitalGain": ZERO, "/qdcgNetGain": ZERO,
            "/schedule1Income": ZERO, "/adjustments": ZERO,
            "/canBeClaimedAsDependent": False, "/spouseItemizesSeparately": False,
            "/dualStatusAlien": False, "/agedBlindBoxes": boxes,
            "/electsToItemize": False, "/qbiDeduction": ZERO, "/schedule1A": ZERO}


def run(verbose=True):
    d = get_pack("us", 2025).build()
    rows, diffs = [], []
    for f in sorted(DATA.glob("AG-*.json")):
        rec = json.loads(f.read_text())
        g = Graph(d, values(rec["input"]))
        got = {k: g.get(p) for k, p in FIELDS.items()}
        for k, r in got.items():
            # interest and dividends are rounded only when they enter line 9
            v = whole_dollars(r.value) if k in ("taxable_interest",
                                                  "ordinary_dividends") else r.value
            if not r.complete or int(v) != rec["gold"][k]:
                diffs.append({"case": rec["input"]["case_id"], "field": k,
                              "fact_graph": str(v), "ty2025": rec["gold"][k]})
        rows.append(rec["input"]["case_id"])
    out = {"cases": len(rows), "fields_compared": len(rows) * len(FIELDS),
           "disagreements": diffs}
    OUT.write_text(json.dumps(out, indent=1))
    if verbose:
        print(f"{len(rows)} cases, {len(rows) * len(FIELDS)} fields, "
              f"{len(diffs)} disagreements")
        for x in diffs[:20]:
            print(" ", x)
    return out


if __name__ == "__main__":
    run()
