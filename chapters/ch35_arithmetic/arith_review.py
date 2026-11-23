"""Scoring Experiment 2 (Owen, 27 September 2027).

The stated answer is scored, as Chapter 34 taught: the bold headline
for answer_first, the 'TAX:' line for work_first, the engine's result
for the tool format (after checking the arguments). Every text answer
also goes through the arithmetic verifier. Rows the rules below cannot
score were read by hand; HAND records them.

    python -m chapters.ch35_arithmetic.arith_review
"""
import json
import re
from collections import Counter
from pathlib import Path

from levy.arith import tools
from levy.arith.verifier import expressions, final_amount
from levy.correctness.detect import headline_amount, working_result
from levy.core.money import D

HERE = Path(__file__).resolve().parent
HAND = {}


def stated(row):
    if row["fmt"] == "answer_first":
        return headline_amount(row["text"])
    if row["fmt"] == "work_first":
        return final_amount(row["text"])
    return None


def tool_result(row, case):
    m = re.search(r"\{.*\}", row["text"], re.S)
    if not m:
        return None, "no json"
    try:
        call = json.loads(m.group(0))
        name, args = call["tool"], call["args"]
        if isinstance(args.get("year"), str) and args["year"].isdigit():
            args["year"] = int(args["year"])
        got = tools.call(name, args)
    except (ValueError, KeyError, TypeError) as e:
        return None, f"tool error: {e}"
    want = case["args"]
    wrong = [k for k in want if str(args.get(k)) != str(want[k])]
    if name != case["tool"]:
        wrong.append("tool")
    return got, ",".join(wrong) or "ok"


def review():
    d = json.loads((HERE / "arith_results.json").read_text())
    cs = {c["id"]: c for c in d["cases"]}
    out = []
    for r in d["rows"]:
        c = cs[r["id"]]
        gold = D(c["gold"])
        rec = {"id": r["id"], "fmt": r["fmt"], "sample": r["sample"],
               "qd": c["tool"] == "qdcg_worksheet",
               "table": int(c["args"]["taxable_income"]) < 100_000}
        if r["fmt"].startswith("tool"):
            got, args = tool_result(r, c)
            rec.update(answer=str(got), args=args,
                       right=got is not None and got == gold)
        else:
            s = HAND.get((r["id"], r["fmt"], r["sample"]), stated(r))
            w = working_result(r["text"])
            rec.update(answer=str(s), right=s is not None and abs(s - gold)
                       <= 0, off=str(s - gold) if s is not None else None,
                       working_right=w is not None and w == gold,
                       expr_errors=len(expressions(r["text"])))
        out.append(rec)
    return out


def summary(rows=None):
    rows = rows or review()
    s = {}
    for fmt in ("answer_first", "work_first", "tool", "tool_v2"):
        rs = [r for r in rows if r["fmt"] == fmt]
        d = {"n": len(rs), "right": sum(r["right"] for r in rs),
             "right_table": sum(r["right"] for r in rs if r["table"]),
             "n_table": sum(r["table"] for r in rs),
             "right_schedule": sum(r["right"] for r in rs
                                   if not r["table"] and not r["qd"]),
             "n_schedule": sum(not r["table"] and not r["qd"] for r in rs),
             "right_qd": sum(r["right"] for r in rs if r["qd"]),
             "n_qd": sum(r["qd"] for r in rs)}
        if fmt.startswith("tool"):
            d["args"] = dict(Counter(r["args"] for r in rs))
        else:
            d["wrong_with_expr_error"] = sum(
                (not r["right"]) and r["expr_errors"] > 0 for r in rs)
            d["right_with_expr_error"] = sum(
                r["right"] and r["expr_errors"] > 0 for r in rs)
            d["wrong_working_right"] = sum(
                (not r["right"]) and r["working_right"] for r in rs)
        s[fmt] = d
    return s


if __name__ == "__main__":
    rows = review()
    for r in rows:
        if not r["right"]:
            print(r)
    print(json.dumps(summary(rows), indent=1))
