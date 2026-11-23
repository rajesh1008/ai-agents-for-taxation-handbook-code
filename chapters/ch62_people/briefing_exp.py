"""Experiment 3: does training material that names error families
change what a reviewer catches? (Chapter 62)

The trainee is a model, grok-4.20, standing in for a new reviewer: the
experiment tests the training material, not people. It reviews the
proposals of Chapter 58's natural set (120 messy documents, seed 5801:
48 wrong but complete answers from qwen2.5 3B and grok-4.20 itself)
plus 48 right proposals drawn from the same documents (seed 62), under
three briefings added to the reviewer's instructions:
  NONE      Chapter 58's confirm design, as it was
  GENERIC   "proposals are sometimes wrong; check carefully"
  FAMILIES  the error families seen in earlier gold sets (Chapters 56
            and 58, Part 1), each with one example, none taken from
            these 120 documents
Scored as in Chapter 58: caught = rejected or changed; false alarm = a
right proposal rejected or changed. Calls are cached; reruns replay.
Writes briefing_results.json.
Run: python3 -m chapters.ch62_people.briefing_exp
"""
import json
import random
from pathlib import Path

from levy.llm import client as C


def _no_ollama(*a, **k):
    raise RuntimeError("cache only for local models")


C.LLM._ollama = _no_ollama

from chapters.ch56_economics.docs import FIELDS, build  # noqa: E402
from chapters.ch56_economics.extract import read_json  # noqa: E402
from levy.evals.stats import mcnemar  # noqa: E402
from chapters.ch58_human_review.review_exp import (  # noqa: E402
    G420, PLAIN, REVIEW_SYS, differs, fmt, natural, review_schema)

HERE = Path(__file__).parent
GENERIC = ("Proposals are sometimes wrong. Compare every proposed figure "
           "with the document carefully before you approve.")
FAMILIES = (
    "Errors found in this firm's earlier reviews, by family:\n"
    "1. Space as thousands separator: a document prints 11 516.17 and "
    "the proposal says 516.17. Read every digit before a space.\n"
    "2. Dropped digit: 4,215.30 proposed as 415.30.\n"
    "3. Transposed digits: 3,862.00 proposed as 3,682.00.\n"
    "4. Swapped boxes: box 1 and box 2 values exchanged.\n"
    "5. Shifted decimal: 912.40 proposed as 91.24.\n"
    "For every box, find the printed characters and compare them digit "
    "by digit with the proposal.")
ARMS = {"NONE": "", "GENERIC": GENERIC, "FAMILIES": FAMILIES}


def right_proposals(docs, wrong_idx, n=48, seed=62):
    rng = random.Random(seed)
    pool = [i for i, d in enumerate(docs) if i not in wrong_idx
            and all(d["truth"].get(k) is not None
                    for k, _ in FIELDS[d["kind"]])]
    out = []
    for i in sorted(rng.sample(pool, n)):
        keys = [k for k, _ in FIELDS[docs[i]["kind"]]]
        out.append({"i": i, "proposal": {k: docs[i]["truth"][k]
                                         for k in keys},
                    "seeded": None, "field": None, "source": "right"})
    return out


def review(docs, props, briefing):
    sys_ = REVIEW_SYS + ("\n\n" + briefing if briefing else "")
    rows, usd = [], 0.0
    for pr in props:
        d = docs[pr["i"]]
        p = "\n".join(f"{k}: {fmt(v) if v is not None else 'null'}"
                      for k, v in pr["proposal"].items())
        llm = C.LLM(backend="xai", model=G420, temperature=0.0,
                    max_tokens=400,
                    response_format=review_schema(d["kind"], False))
        r = llm.complete(sys_, f"Document type: {d['kind']}\n\n"
                         f"{d['text']}\n\n" + PLAIN.format(p=p))
        a = read_json(r.text) or {"approve": True, "values": {}}
        rows.append(a)
        usd += r.cost_usd or 0.0
    return rows, usd


def score(rows, props, docs):
    out = {}
    for x, pr in zip(rows, props):
        changed = any(differs(x.get("values", {}).get(k), v)
                      for k, v in pr["proposal"].items())
        flagged = (not x.get("approve", True)) or changed
        s = out.setdefault(pr["source"], {"n": 0, "flagged": 0,
                                          "fixed": 0})
        s["n"] += 1
        s["flagged"] += flagged
        if pr["seeded"]:
            f = pr["field"]
            s["fixed"] += not differs(x.get("values", {}).get(f),
                                      docs[pr["i"]]["truth"].get(f))
    return out


def flags(rows, props):
    return [(not x.get("approve", True)) or any(
        differs(x.get("values", {}).get(k), v)
        for k, v in pr["proposal"].items())
        for x, pr in zip(rows, props)]


def main():
    docs = build(seed=5801, n=40, messy_share=1.0)
    wrong = natural(docs)
    for w in wrong:
        w["seeded"] = "natural"
    right = right_proposals(docs, {w["i"] for w in wrong})
    props = wrong + right
    res = {"wrong": len(wrong), "right": len(right), "arms": {}}
    fl = {}
    for name, text in ARMS.items():
        rows, usd = review(docs, props, text)
        res["arms"][name] = {"score": score(rows, props, docs),
                             "usd": round(usd, 4)}
        fl[name] = flags(rows, props)
        print(name, res["arms"][name])
    nw = len(wrong)
    res["mcnemar_wrong"] = {
        a: mcnemar(fl[a][:nw], fl["NONE"][:nw])
        for a in ("GENERIC", "FAMILIES")}
    res["mcnemar_right"] = {
        a: mcnemar(fl[a][nw:], fl["NONE"][nw:])
        for a in ("GENERIC", "FAMILIES")}
    print(res["mcnemar_wrong"], res["mcnemar_right"])
    (HERE / "briefing_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
