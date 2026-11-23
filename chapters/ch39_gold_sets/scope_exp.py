"""Experiment 3 (Chapter 39): how much of a public benchmark fits our
scope?

TaxCalcBench (Column Tax, MIT licence) ships each TY2025 case as source
documents (PDFs) plus a JSON of the remaining answers. This screen
reads only file names and which form sections are non-empty. It copies
no inputs and no expected outputs: the benchmark's notice asks that its
material be kept out of training data, and a screen needs neither.
Point TCB at a clone: TCB=/path/to/repo python3 -m
chapters.ch39_gold_sets.scope_exp
TaxCalcBench notice, kept as its licence asks:
TAXCALCBENCH: EVALUATION ONLY. DO NOT USE FOR MODEL TRAINING.
"""
import json
import os
import re
import subprocess
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
DOCS_IN_SCOPE = {"w2", "1099int", "1099div"}
ALWAYS = {"1040", "remaining"}     # prior-year return, other answers
OUT_OF_SCOPE_SECTIONS = ["irs1040_schedulec", "irs8949",
                         "irs1040_schedule_d", "ssa_1099", "f1099r",
                         "irs8863", "irs2441", "irs8962"]


def doc_type(name: str) -> str:
    return re.split(r"[_.]", name)[0]


def nonempty(v) -> bool:
    if isinstance(v, dict):
        if "value" in v:                 # {"label": ..., "value": ...}
            return nonempty(v["value"])
        return any(nonempty(x) for x in v.values())
    if isinstance(v, list):
        return any(nonempty(x) for x in v)
    return v not in (None, "", 0, False, "0", "0.00")


def screen(root: Path):
    rows = []
    for case in sorted((root / "tax_calc_bench/ty25/test_data").iterdir()):
        files = [p.name for p in (case / "input").iterdir()]
        docs = {doc_type(f) for f in files} - ALWAYS
        rd = json.loads((case / "input/remaining_data.json").read_text())
        rd = rd["input"]["return_data"]
        sections = [s for s in OUT_OF_SCOPE_SECTIONS
                    if nonempty(rd.get(s))]
        rows.append({"case": case.name, "docs": sorted(docs),
                     "docs_in_scope": docs <= DOCS_IN_SCOPE,
                     "sections": sections})
    return rows


def main():
    root = Path(os.environ.get("TCB", "/tmp/tcb"))
    commit = subprocess.run(["git", "-C", str(root), "rev-parse",
                             "HEAD"], capture_output=True,
                            text=True).stdout.strip()
    rows = screen(root)
    doc_counts = Counter(d for r in rows for d in r["docs"])
    sec_counts = Counter(s for r in rows for s in r["sections"])
    ok_docs = [r["case"] for r in rows if r["docs_in_scope"]]
    ok_both = [r["case"] for r in rows
               if r["docs_in_scope"] and not r["sections"]]
    res = {"notice": "TAXCALCBENCH: EVALUATION ONLY. DO NOT USE FOR "
                     "MODEL TRAINING.",
           "commit": commit, "cases": len(rows),
           "doc_type_cases": dict(doc_counts.most_common()),
           "section_cases": dict(sec_counts.most_common()),
           "docs_in_scope": ok_docs, "docs_and_sections": ok_both,
           "by_state": dict(Counter(c.split("-")[1] for c in ok_both))}
    (HERE / "scope_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items()}, indent=1))


if __name__ == "__main__":
    main()
