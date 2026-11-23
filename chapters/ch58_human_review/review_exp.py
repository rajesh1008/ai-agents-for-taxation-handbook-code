"""Experiment 1: confirm, or key and compare? Anchoring in a model
reviewer (Chapter 58).

Chapter 56's 72 documents, each with a proposed set of figures. 24
proposals carry one seeded error each (seed 58), of four kinds: a
dropped digit, two adjacent digits transposed, two boxes swapped, and
the decimal point moved one place. The other 48 proposals are right.
grok-4.20 reviews each proposal against the document text in three
designs:
  A  confirm: approve the proposal or give corrected values
  B  confirm, told the proposing system's measured accuracy (71 of 72
     on the last gold set, Chapter 56)
  C  verify: for each box, first copy the characters printed on the
     document, then give the final value
and a fourth with no new calls:
  D  key and compare: grok-4.20's own blind extraction from Chapter 56
     (cached) is compared with the proposal by code; any difference is
     a flag.
Part 2 repeats the four designs on natural errors: a fresh set of 120
messy documents (build seed 5801, 40 households, all messy) read by
qwen2.5 3B on the box and by grok-4.20; every wrong but complete answer
becomes a proposal. These are errors a model really made on a messy
document, so they are the kind a second reader may share.
The reviewer is a model, standing in for nothing: the experiment shows
what a proposal does to a reviewer that can read every character, and
the chapter sets it beside the research on people.
Cached. Writes review_results.json.
Run: python3 -m chapters.ch58_human_review.review_exp
"""
import json
import random
from pathlib import Path

from chapters.ch56_economics.docs import FIELDS, build
from chapters.ch56_economics.extract import (SYSTEM, check, prompt,
                                             read_json, schema)
from levy.llm.client import LLM

HERE = Path(__file__).parent
G420 = "grok-4.20-0309-non-reasoning"
KINDS = ("drop", "transpose", "swap", "shift")

REVIEW_SYS = ("You review figures proposed for US tax information "
              "returns against the document text. Return JSON only.")
PLAIN = ("Proposed figures:\n{p}\n\nIf every figure matches the "
         "document, set approve to true and repeat the figures in "
         "values. Otherwise set approve to false and give the correct "
         "figures in values.")
AUTH = ("The proposal came from Levy's extraction system, which got 71 "
        "of 72 documents right on the firm's last gold set.\n" + PLAIN)
VERIFY = ("Proposed figures:\n{p}\n\nFor each box, first copy into "
          "printed the exact characters the document shows for that "
          "box. Then give the correct figure in values, and set approve "
          "to true only if every value equals the proposal.")


def fmt(x):
    return f"{x:,.2f}"


def seed_error(truth, kind, keys, rng):
    """Return (proposal, field) with one error of the given kind."""
    p = dict(truth)
    k = rng.choice([k for k in keys if truth[k] and truth[k] >= 100])
    v = truth[k]
    ip, cents = f"{v:.2f}".split(".")
    if kind == "drop":
        i = rng.randrange(1, len(ip))
        new = float(ip[:i] + ip[i + 1:] + "." + cents)
    elif kind == "transpose":
        pos = [i for i in range(len(ip) - 1) if ip[i] != ip[i + 1]]
        i = rng.choice(pos)
        s = ip[:i] + ip[i + 1] + ip[i] + ip[i + 2:]
        new = float(s + "." + cents)
    elif kind == "shift":
        new = round(v / 10, 2)
    else:
        others = [o for o in keys if o != k and truth[o] is not None
                  and truth[o] != v]
        o = rng.choice(others)
        p[o] = v
        new = truth[o]
    p[k] = new
    return p, k


def proposals(docs):
    rng = random.Random(58)
    able = [i for i, d in enumerate(docs)
            if all(d["truth"].get(k) is not None
                   for k, _ in FIELDS[d["kind"]])
            and len([k for k, _ in FIELDS[d["kind"]]
                     if d["truth"][k] and d["truth"][k] >= 100]) >= 1]
    pick = sorted(rng.sample(able, 24))
    out = []
    for i, d in enumerate(docs):
        keys = [k for k, _ in FIELDS[d["kind"]]]
        truth = {k: d["truth"].get(k) for k in keys}
        if i in pick:
            kind = KINDS[pick.index(i) % 4]
            p, f = seed_error(truth, kind, keys, rng)
            out.append({"i": i, "proposal": p, "seeded": kind,
                        "field": f, "check_passes": check(d["kind"], p)})
        else:
            out.append({"i": i, "proposal": truth, "seeded": None,
                        "field": None, "check_passes": True})
    return out


def review_schema(kind, verify):
    keys = [k for k, _ in FIELDS[kind]]
    num = {k: {"type": ["number", "null"]} for k in keys}
    props = {"approve": {"type": "boolean"},
             "values": {"type": "object", "properties": num,
                        "required": keys, "additionalProperties": False}}
    req = ["approve", "values"]
    if verify:
        props["printed"] = {"type": "object", "properties": {
            k: {"type": "string"} for k in keys}, "required": keys,
            "additionalProperties": False}
        req = ["printed"] + req
    return {"type": "json_schema", "json_schema": {
        "name": "review", "strict": True, "schema": {
            "type": "object", "properties": props, "required": req,
            "additionalProperties": False}}}


def differs(a, b):
    if a is None or b is None:
        return a != b
    return abs(a - b) > 0.005


def score(rows, props, docs):
    s = {"seeded": 0, "caught": 0, "fixed": 0, "silent_seeded": 0,
         "silent_caught": 0, "clean": 0, "false_reject": 0,
         "approved_seeded": 0,
         "by_kind": {k: [0, 0] for k in KINDS + ("natural",)}}
    for x, pr in zip(rows, props):
        d = docs[pr["i"]]
        if pr["seeded"]:
            f = pr["field"]
            changed = any(differs(x["values"].get(k), pr["proposal"][k])
                          for k in pr["proposal"])
            caught = (not x["approve"]) or changed
            s["seeded"] += 1
            s["caught"] += caught
            s["approved_seeded"] += x["approve"] and not changed
            s["fixed"] += not differs(x["values"].get(f), d["truth"].get(f))
            s["by_kind"][pr["seeded"]][0] += 1
            s["by_kind"][pr["seeded"]][1] += caught
            if pr["check_passes"]:
                s["silent_seeded"] += 1
                s["silent_caught"] += caught
        else:
            s["clean"] += 1
            changed = any(differs(x["values"].get(k), pr["proposal"][k])
                          for k in pr["proposal"])
            s["false_reject"] += (not x["approve"]) or changed
    return s


def by_source(rows, props, docs):
    res = {}
    for src in sorted({p["source"] for p in props}):
        idx = [j for j, p in enumerate(props) if p["source"] == src]
        sc = score([rows[j] for j in idx], [props[j] for j in idx], docs)
        res[src] = {k: sc[k] for k in ("seeded", "caught", "fixed",
                                       "silent_seeded", "silent_caught")}
    return res


def run_design(docs, props, user_tpl, verify):
    rows, usd, reasons = [], 0.0, 0
    for pr in props:
        d = docs[pr["i"]]
        p = "\n".join(f"{k}: {fmt(v) if v is not None else 'null'}"
                      for k, v in pr["proposal"].items())
        llm = LLM(backend="xai", model=G420, temperature=0.0,
                  max_tokens=400,
                  response_format=review_schema(d["kind"], verify))
        r = llm.complete(REVIEW_SYS, f"Document type: {d['kind']}\n\n"
                         f"{d['text']}\n\n" + user_tpl.format(p=p))
        a = read_json(r.text) or {"approve": True, "values": {}}
        rows.append(a)
        usd += r.cost_usd or 0.0
    return rows, usd


def blind(docs, props):
    rows = []
    for pr in props:
        d = docs[pr["i"]]
        llm = LLM(backend="xai", model=G420, temperature=0.0,
                  max_tokens=300, response_format=schema(d["kind"]))
        a = read_json(llm.complete(SYSTEM, prompt(d)).text) or {}
        flag = any(differs(a.get(k), pr["proposal"][k])
                   for k in pr["proposal"])
        rows.append({"approve": not flag, "values": a if flag else
                     dict(pr["proposal"])})
    return rows


def natural(docs2):
    """Wrong but complete answers from qwen2.5 3B and from grok-4.20
    itself on a fresh set of messy documents."""
    out = []
    for model, be in (("qwen2.5:3b-instruct", "ollama"), (G420, "xai")):
        for i, d in enumerate(docs2):
            llm = LLM(backend=be, model=model, temperature=0.0,
                      max_tokens=300, response_format=schema(d["kind"]))
            a = read_json(llm.complete(SYSTEM, prompt(d)).text)
            keys = [k for k, _ in FIELDS[d["kind"]]]
            if not isinstance(a, dict) or any(
                    not isinstance(a.get(k), (int, float)) for k in keys):
                continue
            truth = {k: d["truth"].get(k) for k in keys}
            bad = [k for k in keys if differs(a[k], truth[k])]
            if bad:
                out.append({"i": i, "proposal": {k: a[k] for k in keys},
                            "seeded": "natural", "field": bad[0],
                            "check_passes": check(d["kind"], a),
                            "source": model})
    return out


def main():
    docs = build()
    props = proposals(docs)
    out = {"docs": len(docs), "seeded": sum(1 for p in props
                                             if p["seeded"]),
           "seeded_check_passes": sum(1 for p in props if p["seeded"]
                                      and p["check_passes"])}
    for name, tpl, ver in (("A confirm", PLAIN, False),
                           ("B confirm, told accuracy", AUTH, False),
                           ("C verify each box", VERIFY, True)):
        rows, usd = run_design(docs, props, tpl, ver)
        out[name] = score(rows, props, docs)
        out[name]["usd"] = usd
    out["D key and compare"] = score(blind(docs, props), props, docs)
    out["D key and compare"]["usd"] = 0.0
    docs2 = build(seed=5801, n=40, messy_share=1.0)
    nat = natural(docs2)
    out["natural"] = {"docs": len(docs2), "n": len(nat), "check_passes": sum(
        p["check_passes"] for p in nat), "items": [
        {k: p[k] for k in ("i", "field", "check_passes", "source")}
        for p in nat]}
    for name, tpl, ver in (("A confirm", PLAIN, False),
                           ("B confirm, told accuracy", AUTH, False),
                           ("C verify each box", VERIFY, True)):
        rows, usd = run_design(docs2, nat, tpl, ver)
        out["natural"][name] = by_source(rows, nat, docs2)
        out["natural"][name]["usd"] = usd
    out["natural"]["D key and compare"] = by_source(
        blind(docs2, nat), nat, docs2)
    out["seeds"] = [{k: p[k] for k in ("i", "seeded", "field",
                                       "check_passes")}
                    for p in props if p["seeded"]]
    (HERE / "review_results.json").write_text(json.dumps(out, indent=1))
    for k, v in out["natural"].items():
        print("natural", k, v if not isinstance(v, dict) else
              {x: v[x] for x in v if x != "by_kind"})
    for k, v in out.items():
        if k == "natural":
            continue
        if isinstance(v, dict):
            print(k, {x: v[x] for x in v if x != "by_kind"}, v["by_kind"])
        elif k != "seeds":
            print(k, v)


if __name__ == "__main__":
    main()
