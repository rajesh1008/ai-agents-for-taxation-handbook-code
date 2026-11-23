"""Experiment 3: the arithmetic verifier on saved traces.

Two checks against two label sets:
- Experiment 2's 96 text answers (scored against the engine);
- Chapter 34's 36 answers to the six computation probes, P09 to P14
  (Julia's hand labels).
For each answer: does the expression check flag it, does the claim
check (stated amount against the engine) flag it, and was it wrong?

    python -m chapters.ch35_arithmetic.verify_exp
"""
import json
from pathlib import Path

from levy.arith.verifier import claims, expressions

from chapters.ch34_hallucination_taxonomy.probe_review import LABELS
from chapters.ch34_hallucination_taxonomy.probes import PROBES
from .arith_review import review

HERE = Path(__file__).resolve().parent
CH34 = HERE.parent / "ch34_hallucination_taxonomy"
GOLD34 = {"P09": [30322], "P10": [5551], "P11": [21024],
          "P12": [23900], "P13": [0, 500], "P14": [1675]}


def _tally(items):
    out = {}
    for name in ("expr", "claim", "either"):
        out[name] = {
            "flag_wrong": sum(i[name] and i["wrong"] for i in items),
            "flag_right": sum(i[name] and not i["wrong"] for i in items),
            "miss": sum((not i[name]) and i["wrong"] for i in items)}
    out["n"], out["wrong"] = len(items), sum(i["wrong"] for i in items)
    return out


def run():
    d = json.loads((HERE / "arith_results.json").read_text())
    gold = {c["id"]: c["gold"] for c in d["cases"]}
    rv = {(r["id"], r["fmt"], r["sample"]): r for r in review()}
    exp2 = []
    for r in d["rows"]:
        if r["fmt"] not in ("answer_first", "work_first"):
            continue
        cl = claims(r["text"], gold[r["id"]], tolerance=0)
        key = "headline" if r["fmt"] == "answer_first" else "final"
        x = {"expr": bool(expressions(r["text"])),
             "claim": not cl.get(key, False),
             "wrong": not rv[(r["id"], r["fmt"], r["sample"])]["right"]}
        x["either"] = x["expr"] or x["claim"]
        exp2.append(x)
    rows = json.loads((CH34 / "probe_results.json").read_text())["rows"]
    ch34 = []
    for r in rows:
        if r["id"] not in GOLD34:
            continue
        lab = LABELS[(r["cond"], r["id"])][r["sample"]][0]
        ok = [claims(r["text"], g).get("headline", True)
              for g in GOLD34[r["id"]]]
        x = {"expr": bool(expressions(r["text"])),
             "claim": not any(ok),
             "wrong": lab not in ("R", "RW", "A"), "cond": r["cond"]}
        x["either"] = x["expr"] or x["claim"]
        ch34.append(x)
    out = {"exp2": _tally(exp2),
           "ch34_packet": _tally([i for i in ch34 if i["cond"] == "packet"]),
           "ch34_closed": _tally([i for i in ch34 if i["cond"] == "closed"])}
    (HERE / "verify_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
