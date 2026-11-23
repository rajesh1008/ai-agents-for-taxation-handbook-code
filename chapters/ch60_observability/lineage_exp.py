"""Experiment 2: lineage for one return, declared and discovered
(Chapter 60).

The Carters' TY2026 return (Chapter 25's household, Levy's 2026
engine). Documents yield facts by a fixed map. Lines come from facts in
two ways:
  declared   the map an engineer writes from the form: each fact to the
             line it is entered on, and each line to the totals below it
  discovered perturb each fact by +10% and -10% (zero facts by +1,000),
             recompute the return, and record every line that moved
Compares the two, attaches authorities to lines, checks for lines with
no document upstream or no authority, and then answers two questions:
a corrected 1099-B arrives (what must be redone, and does Form 8879
need a new signature under Publication 1345's $50 / $14 rule?), and a
notice asks where line 7 came from.
No model calls. Writes lineage_results.json.
Run: python3 -m chapters.ch60_observability.lineage_exp
"""
import copy
import json
from decimal import Decimal
from pathlib import Path

from chapters.ch25_preparer.carters2026 import household
from levy.obs.lineage import Lineage, perturb_edges
from levy.prepare.engine2026 import compute

HERE = Path(__file__).parent
W2 = {0: "W-2 Corwin", 1: "W-2 Brightline", 2: "W-2 Tessellate"}

# fact name -> (document, getter-path)
FACTS = {}
for i, doc in W2.items():
    for f in ("wages", "fed_withholding", "medicare_wages",
              "medicare_withheld"):
        FACTS[f"{doc}.{f}"] = (doc, ("w2s", i, f))
FACTS.update({
    "interest": ("1099-INT", ("interest",)),
    "ordinary_dividends": ("1099-DIV", ("ordinary_dividends",)),
    "qualified_dividends": ("1099-DIV", ("qualified_dividends",)),
    "lot0.proceeds": ("1099-B Fidelis", ("sales", 0, "proceeds")),
    "lot1.proceeds": ("1099-B Fidelis", ("sales", 1, "proceeds")),
    "lot2.proceeds": ("1099-B Fidelis", ("sales", 2, "proceeds")),
    "lot3.proceeds": ("1099-B Fidelis", ("sales", 3, "proceeds")),
    "vest0.fmv": ("Vest statement TSL-24", ("vests", 0, "fmv_per_share")),
    "vest1.fmv": ("Vest statement TSL-25", ("vests", 1, "fmv_per_share")),
    "btc.proceeds": ("1099-DA Keystone", ("sales", 4, "proceeds")),
    "btc.basis": ("Keystone trade history", ("basis_records", 0, "basis")),
    "rental.rents": ("Rental ledger", ("rentals", 0, "rents")),
    "rental.basis": ("Depreciation schedule",
                     ("rentals", 0, "building_basis")),
    "rental.suspended": ("TY2025 Schedule E",
                         ("rentals", 0, "prior_suspended_loss")),
    "mortgage_interest": ("Form 1098", ("itemized", "mortgage_interest")),
    "real_estate_tax": ("Property tax bill",
                        ("itemized", "real_estate_tax")),
    "state_local_tax": ("State tax records",
                        ("itemized", "state_local_income_tax")),
    "charity": ("Charity receipts and DAF letter",
                ("itemized", "charity_cash")),
    "care_expenses": ("Childcare statement", ("care_expenses",)),
})

# declared: fact -> entry line (an engineer's reading of the form)
ENTRY = {"wages": "1a wages", "fed_withholding": "25a W-2 withholding",
         "medicare_wages": "Sch 2 line 11 additional Medicare (8959)",
         "medicare_withheld": "25c other withholding (8959)",
         "interest": "2b taxable interest",
         "ordinary_dividends": "3b ordinary dividends",
         "qualified_dividends": "3a qualified dividends",
         "proceeds": "7 capital gain or (loss)",
         "fmv": "7 capital gain or (loss)",
         "basis": "7 capital gain or (loss)",
         "rents": "Sch 1 line 5 rental",
         "suspended": "Sch 1 line 5 rental",
         "mortgage_interest": "Sch A total",
         "real_estate_tax": "Sch A total", "state_local_tax": "Sch A total",
         "charity": "Sch A total",
         "care_expenses": "Sch 3 line 2 dependent care",
         "rental.basis": "Sch 1 line 5 rental"}
TOTALS = {  # line -> lines it flows into on the face of the form
    "1a wages": ["9 total income"], "2b taxable interest": ["9 total income"],
    "3b ordinary dividends": ["9 total income"],
    "3a qualified dividends": ["16 tax"],
    "7 capital gain or (loss)": ["9 total income"],
    "Sch 1 line 5 rental": ["9 total income"],
    "9 total income": ["11 AGI"], "11 AGI": ["15 taxable income"],
    "Sch A total": ["12 deduction"], "12 deduction": ["15 taxable income"],
    "15 taxable income": ["16 tax"], "16 tax": ["22 tax after credits"],
    "Sch 3 line 2 dependent care": ["22 tax after credits"],
    "19 CTC/ODC": ["22 tax after credits"],
    "22 tax after credits": ["24 total tax"],
    "Sch 2 line 11 additional Medicare (8959)": ["24 total tax"],
    "Sch 2 line 12 NIIT (8960)": ["24 total tax"],
    "24 total tax": ["34 overpaid", "37 amount you owe"],
    "25a W-2 withholding": ["33 total payments"],
    "25c other withholding (8959)": ["33 total payments"],
    "33 total payments": ["34 overpaid", "37 amount you owe"],
}
AUTH = {
    "1a wages": ["IRC 61", "Form 1040"], "2b taxable interest": ["IRC 61"],
    "3a qualified dividends": ["IRC 1(h)(11)"],
    "3b ordinary dividends": ["IRC 61"],
    "7 capital gain or (loss)": ["IRC 1001", "IRC 1211", "Form 8949",
                                "Schedule D"],
    "Sch 1 line 5 rental": ["IRC 469", "IRC 168", "Schedule E",
                            "Form 8582"],
    "9 total income": ["Form 1040"], "11 AGI": ["IRC 62"],
    "Sch A total": ["IRC 163(h)", "IRC 164", "IRC 170",
                    "Pub. L. 119-21"],
    "12 deduction": ["IRC 63"], "15 taxable income": ["IRC 63"],
    "16 tax": ["IRC 1", "Rev. Proc. 2025-32"],
    "Sch 3 line 2 dependent care": ["IRC 21", "Form 2441"],
    "19 CTC/ODC": ["IRC 24", "Form 8812"],
    "22 tax after credits": ["Form 1040"],
    "Sch 2 line 11 additional Medicare (8959)": ["IRC 3101(b)(2)",
                                                 "Form 8959"],
    "Sch 2 line 12 NIIT (8960)": ["IRC 1411", "Form 8960"],
    "24 total tax": ["Form 1040"], "25a W-2 withholding": ["IRC 31"],
    "25c other withholding (8959)": ["IRC 31", "Form 8959"],
    "27 earned income credit": ["IRC 32"],
    "28 additional child tax credit": ["IRC 24(h)"],
    "33 total payments": ["Form 1040"], "34 overpaid": ["Form 1040"],
    "37 amount you owe": ["Form 1040"],
    "Sch 3 line 5b energy": ["Pub. L. 119-21", "IRS FS-2025-05"],
}


def _get(h, path):
    o = h
    for p in path[:-1]:
        o = o[p] if isinstance(p, int) else getattr(o, p)
    return o, path[-1]


def variant(path, factor=None, add=None):
    def fn():
        h = copy.deepcopy(household())
        o, k = _get(h, path)
        v = getattr(o, k)
        nv = v + add if add is not None else (v * factor).quantize(
            Decimal("0.01"))
        object.__setattr__(o, k, nv) if hasattr(o, "__dataclass_fields__") \
            else setattr(o, k, nv)
        return compute(h).lines
    return fn


def declared_lines(fact):
    leaf = fact.split(".")[-1]
    start = ENTRY.get(fact) or ENTRY.get(leaf)
    out, todo = set(), [start] if start else []
    while todo:
        x = todo.pop()
        if x in out:
            continue
        out.add(x)
        todo += TOTALS.get(x, [])
    return out


def main():
    h = household()
    base = compute(h).lines
    disc = {}
    for f, (doc, path) in FACTS.items():
        o, k = _get(h, path)
        v = getattr(o, k)
        vs = [(f, variant(path, add=Decimal(1000)))] if v == 0 else \
            [(f, variant(path, Decimal("1.1"))),
             (f + "#", variant(path, Decimal("0.9")))]
        moved = perturb_edges(base, vs)
        disc[f] = set().union(*moved.values())
    out = {"facts": len(FACTS), "documents": len({d for d, _ in
                                                   FACTS.values()}),
           "lines": len(base), "per_fact": {}}
    missed_total = phantom_total = 0
    for f in FACTS:
        dl = declared_lines(f)
        dl = {x for x in dl if x in base}
        missed = sorted(disc[f] - dl)
        phantom = sorted(dl - disc[f])
        missed_total += len(missed)
        phantom_total += len(phantom)
        out["per_fact"][f] = {"discovered": len(disc[f]),
                              "declared": len(dl), "missed": missed,
                              "not_live": phantom}
    out["missed_edges"] = missed_total
    out["not_live_edges"] = phantom_total
    # build the graph from discovered edges plus line totals
    G = Lineage()
    for d in {d for d, _ in FACTS.values()}:
        G.node(d, "document")
    for line in base:
        G.node(line, "line")
    for f, (d, _) in FACTS.items():
        G.node(f, "fact")
        G.edge(d, f)
        for line in disc[f]:
            G.edge(f, line)
    for line, cites in AUTH.items():
        for c in cites:
            if c not in G.kind:
                G.node(c, "authority")
            if line in G.kind:
                G.edge(line, c)
    out["edges"] = sum(len(v) for v in G.down.values())
    out["orphan_lines"] = sorted(G.orphans())
    out["unsupported_lines"] = sorted(G.unsupported())
    # hybrid: add declared edges the perturbation couldn't see (dormant),
    # and the intake questionnaire for dependants
    G.node("Intake questionnaire", "document")
    G.node("dependants", "fact")
    G.edge("Intake questionnaire", "dependants")
    for line in ("19 CTC/ODC", "28 additional child tax credit",
                 "27 earned income credit"):
        G.edge("dependants", line)
    dormant = 0
    for f in FACTS:
        for line in declared_lines(f):
            if line in base and line not in disc[f]:
                G.edge(f, line)
                dormant += 1
    for a, bs in TOTALS.items():
        for b in bs:
            G.edge(a, b)
    out["hybrid_dormant_edges"] = dormant
    out["hybrid_orphan_lines"] = sorted(G.orphans())
    # a notice asks where line 7 came from
    up = G.upstream("7 capital gain or (loss)")
    out["line7_documents"] = sorted(x for x in up
                                    if G.kind[x] == "document")
    out["line7_facts"] = sorted(x for x in up if G.kind[x] == "fact")
    # corrected 1099-B: lot1 proceeds 17,808.00 -> 17,640.00
    h2 = copy.deepcopy(household())
    h2.sales[1].proceeds = Decimal("17640.00")
    new = compute(h2).lines
    changed = {k: [str(base[k]), str(new[k])] for k in base
               if base[k] != new[k]}
    impact = G.downstream("1099-B Fidelis")
    out["corrected_1099b"] = {
        "changed_lines": changed,
        "lineage_predicted_lines": sorted(x for x in impact
                                          if G.kind[x] == "line"),
        "all_changed_predicted": set(changed) <= impact}
    d = lambda k: abs(Decimal(changed[k][1]) - Decimal(changed[k][0])) \
        if k in changed else Decimal(0)
    out["corrected_1099b"]["new_8879_needed"] = bool(
        d("9 total income") > 50 or d("11 AGI") > 50 or
        any(d(k) > 14 for k in ("24 total tax", "25a W-2 withholding",
                                "34 overpaid", "37 amount you owe")))
    (HERE / "lineage_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "per_fact"},
                     indent=1))
    for f, r in out["per_fact"].items():
        if r["missed"] or r["not_live"]:
            print(f, r)


if __name__ == "__main__":
    main()
