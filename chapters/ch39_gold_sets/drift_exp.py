"""Experiment 4 (Chapter 39): what a new tax year does to a gold set.

The same inputs are run through the 2025, 2026 and 2027 rule packs
(lines 1a to 16). Three questions: how many gold lines change, how
many cases cannot tell two years apart (a gold set that cannot tell
the years apart cannot catch a year mix-up), and how many of the
boundary cases still sit on an edge once the thresholds move.
Run: python3 -m chapters.ch39_gold_sets.drift_exp
"""
import json
from pathlib import Path

from levy.rules.factgraph import Graph
from levy.rules.packs import get_pack
from levy.rules.packs.us_federal import YEARS
from chapters.ch18_rules_as_code.golden_ashgrove import FIELDS, values
from chapters.ch39_gold_sets import synth

HERE = Path(__file__).parent
DATA = HERE.parents[1] / "evals" / "datasets" / "ashgrove51"
YRS = (2025, 2026, 2027)
KEY = {"single": "single", "married_filing_jointly": "mfj",
       "married_filing_separately": "mfs", "head_of_household": "hoh",
       "qualifying_surviving_spouse": "mfj"}


def lines(cases):
    out = {}
    for y in YRS:
        d = get_pack("us", y).build()
        for c in cases:
            g = Graph(d, values(c))
            out[(c["case_id"], y)] = {k: int(g.get(p).value)
                                      for k, p in FIELDS.items()}
    return out


def drift(cases):
    L = lines(cases)
    res = {}
    for a, b in ((2025, 2026), (2026, 2027)):
        changed, same16, same_all = 0, [], []
        n_lines = 0
        for c in cases:
            x, y = L[(c["case_id"], a)], L[(c["case_id"], b)]
            diff = [k for k in x if x[k] != y[k]]
            n_lines += len(diff)
            changed += bool(diff)
            if x["tax"] == y["tax"]:
                same16.append(c["case_id"])
            if not diff:
                same_all.append(c["case_id"])
        res[f"{a}->{b}"] = {"cases": len(cases),
                            "cases_changed": changed,
                            "lines_changed": n_lines,
                            "same_line16": len(same16),
                            "same_line16_ids": same16[:12],
                            "identical": len(same_all)}
    return res, L


def edge_survival(cases, L):
    """Bracket edges (taxable income, both sides within $1) per year."""
    out = {}
    for y in YRS:
        br = YEARS[y]["brackets"].value
        pts = {}
        for c in cases:
            st = KEY[c["filing_status"]]
            pts.setdefault(st, set()).add(
                L[(c["case_id"], y)]["taxable_income"])
        total = hit = 0
        for st, bands in br.items():
            for u, _ in bands[:-1]:
                total += 1
                u = int(u)
                s = pts.get(st, set())
                if (u - 1 in s or u in s) and (u + 1 in s):
                    hit += 1
        out[y] = {"bracket_edges": total, "both_sides_within_1": hit}
    return out


def main():
    ag = [json.loads(p.read_text())["input"]
          for p in sorted(DATA.glob("AG-*.json"))]
    b = synth.boundary_cases()
    res = {}
    for name, cs in (("ashgrove51", ag), ("boundary", b)):
        d, L = drift(cs)
        res[name] = {"drift": d, "edges": edge_survival(cs, L)}
    (HERE / "drift_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
