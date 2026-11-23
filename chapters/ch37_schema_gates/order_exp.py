"""Experiment 4: key order under strict decoding.

Chapter 35's 24 arithmetic cases, asked with a strict JSON schema whose
two keys come in different orders: tax then working, or working then
tax. Decoding writes keys in schema order, so the first schema makes the
model commit to the number before it has worked anything out. Two
samples at temperature 0.7, as in Chapter 35.

    python -m chapters.ch37_schema_gates.order_exp
"""
import json
from pathlib import Path

from chapters.ch35_arithmetic.arith_exp import (SYSTEM, cases, packet,
                                                question)
from levy.llm.client import LLM
from levy.schema import artefacts as A

HERE = Path(__file__).resolve().parent
ORDERS = {"tax_first": A.ARITH_ANSWER_FIRST,
          "working_first": A.ARITH_WORK_FIRST}
ASK = ("Reply in JSON: 'tax' is the line 16 tax in whole dollars as "
       "digits only, and 'working' is your step-by-step working.")


def run(samples=2):
    rows, tok = [], {}
    for name, schema in ORDERS.items():
        llm = LLM(backend="xai", temperature=0.7, max_tokens=900,
                  response_format=A.response_format("tax", schema))
        tin = tout = 0
        for c in cases():
            p = f"{packet(c)}\n\n{question(c)}\n\n{ASK}"
            for s in range(samples):
                r = llm.complete(SYSTEM, p, sample=s)
                tin += r.input_tokens or 0
                tout += r.output_tokens or 0
                try:
                    obj, err = json.loads(r.text), None
                except json.JSONDecodeError as e:
                    obj, err = {}, str(e)
                rows.append({"id": c["id"], "order": name, "sample": s,
                             "tax": obj.get("tax"), "gold": c["gold"],
                             "right": obj.get("tax") == c["gold"],
                             "parse_error": err,
                             "output_tokens": r.output_tokens,
                             "key_order": list(obj),
                             "working_chars": len(obj.get("working",
                                                          "")),
                             "text": r.text})
        tok[name] = {"in": tin, "out": tout}
    out = {"model": "grok-4.20-0309-non-reasoning", "tokens": tok,
           "rows": rows}
    (HERE / "order_results.json").write_text(json.dumps(out, indent=1))
    return out


def summary(d=None):
    d = d or json.loads((HERE / "order_results.json").read_text())
    s = {}
    for name in ORDERS:
        rs = [r for r in d["rows"] if r["order"] == name]
        s[name] = {"n": len(rs), "right": sum(r["right"] for r in rs),
                   "unparsed": [(r["id"], r["sample"], r["output_tokens"])
                                for r in rs if r["parse_error"]],
                   "keys_in_schema_order": sum(
                       r["key_order"] == list(ORDERS[name]["properties"])
                       for r in rs),
                   "mean_working_chars": round(sum(
                       r["working_chars"] for r in rs) / len(rs))}
    s["tokens"] = d["tokens"]
    return s


if __name__ == "__main__":
    run()
    print(json.dumps(summary(), indent=1))
