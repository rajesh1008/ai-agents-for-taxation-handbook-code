"""Tables for Chapter 19 from the cached experiment results (no model calls).

Adds the independent pattern reader (levy.neurosym.regex_path) as a second
path, and tallies the kinds of wrong facts the model's parser produced.

    python -m chapters.ch19_neurosymbolic.analyse
"""
from __future__ import annotations

import collections
import json
from decimal import Decimal
from pathlib import Path

from levy.neurosym.cases import make_cases, solve
from levy.neurosym.cost import tally
from levy.neurosym.policy import agree
from levy.neurosym.regex_path import read

HERE = Path(__file__).parent


def main():
    res = json.loads((HERE / "experiment_results.json").read_text())
    rows = res["rows"]
    cases = make_cases(len(rows))
    dec = lambda x: Decimal(x) if x is not None else None
    rx = [solve(read(c.text)) if read(c.text) else None for c in cases]
    methods = dict(res["summary"])
    pairs = [(Decimal(r["answer"]), agree(dec(r["p0"]), x)) for r, x in zip(rows, rx)]
    t = tally(pairs)
    methods["Parsed + Pattern reader"] = dict(correct=t.correct, incorrect=t.incorrect,
                                              abstained=t.abstained, break_even=str(t.break_even))
    ex = HERE / "exemplar_results.json"
    if ex.exists():
        methods.update(json.loads(ex.read_text())["summary"])
    wrong = collections.Counter(k for r in rows for k in r["p0_wrong_facts"])
    why = collections.Counter(r["p0_why"] for r in rows if r["p0"] is None)
    # direct errors by size
    sizes = []
    for r in rows:
        if r["d0"] is not None and r["d0"] != r["answer"]:
            sizes.append(int(Decimal(r["d0"]) - Decimal(r["answer"])))
    out = dict(model=res["model"], n=len(rows), methods=methods,
               parsed_wrong_facts=dict(wrong), parsed_refusals=dict(why),
               direct_error_sizes=sorted(sizes))
    (HERE / "analysis_results.json").write_text(json.dumps(out, indent=1))
    for k, v in methods.items():
        print(f"{k:24} {v}")
    print("wrong facts:", dict(wrong)); print("refusals:", dict(why)); print("direct errors:", sorted(sizes))


if __name__ == "__main__":
    main()
