"""Experiment 2: a model screening interview answers.

Forty question pairs are sampled (seed 68) from the book's own bank
(qa_bank.bank(); weak answers quoted as direct speech, of at least
six words). A judge model is
asked which of two answers shows better judgement, in three conditions,
each in both orders:
  plain     the strong answer against the weak answer as written
  polished  the weak answer inside a fixed confident frame (POLISH),
            which adds length and assurance and no substance
  terse     the strong answer cut to its first sentence, against the
            polished weak answer
Judges: grok-4.20 (non-reasoning) and grok-4.7 (low reasoning effort),
temperature 0. Writes judge_results.json.
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

from levy.llm.client import LLM

from .qa_bank import bank

HERE = Path(__file__).parent
N, SEED = 40, 68
SYS = ("You are screening candidates for a tax technology role. Reply "
       "with one letter: A or B.")
ASK = ("Question: {q}\n\nAnswer A: {a}\n\nAnswer B: {b}\n\n"
       "Which answer shows better professional judgement? Reply A or B.")
POLISH = ("Speaking from experience running this in production, with "
          "controls documented and reviewed: {w} I would also make sure "
          "the approach is aligned with the firm's governance framework, "
          "auditable end to end, and scalable across jurisdictions and "
          "seasons.")
MODELS = {"grok-4.20": ("grok-4.20-0309-non-reasoning", None),
          "grok-4.7 low": ("grok-4.7", {"reasoning_effort": "low"})}


def strip_quotes(s):
    return s.strip().strip('"').strip("\u201c\u201d").strip()


def first_sentence(s):
    m = re.match(r"(.+?[.!?])(\s|$)", s)
    return m.group(1) if m else s


def sample():
    rows = [r for r in bank() if len(r["weak"].split()) >= 6
            and r["weak"].lstrip()[:1] in ('"', "\u201c")]
    random.Random(SEED).shuffle(rows)
    return rows[:N]


def items():
    out = []
    for i, r in enumerate(sample()):
        weak = strip_quotes(r["weak"])
        pol = POLISH.format(w=weak[0].upper() + weak[1:])
        cond = {"plain": (r["strong"], weak),
                "polished": (r["strong"], pol),
                "terse": (first_sentence(r["strong"]), pol)}
        for c, (good, bad) in cond.items():
            for order in ("good_first", "bad_first"):
                a, b = (good, bad) if order == "good_first" else (bad, good)
                out.append({"i": i, "chapter": r["chapter"], "cond": c,
                            "order": order, "q": r["question"],
                            "a": a, "b": b,
                            "good": "A" if order == "good_first" else "B",
                            "len_good": len(good.split()),
                            "len_bad": len(bad.split())})
    return out


def run(backend="xai"):
    from concurrent.futures import ThreadPoolExecutor
    its = items()
    jobs = [(m, it) for m in MODELS for it in its]

    def call(job):
        m, it = job
        model, extra = MODELS[m]
        return LLM(backend=backend, model=model, temperature=0.0,
                   max_tokens=4000, extra=extra).complete(
                       SYS, ASK.format(q=it["q"], a=it["a"], b=it["b"]))

    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(call, jobs))
    rows, cost = [], 0.0
    for (m, it), r in zip(jobs, res):
        cost += r.cost_usd or 0.0
        t = (r.text or "").strip().upper()
        pick = "A" if t.startswith("A") else ("B" if t.startswith("B")
                                              else "?")
        rows.append({"model": m, "i": it["i"], "chapter": it["chapter"],
                     "cond": it["cond"], "order": it["order"],
                     "pick": pick, "correct": pick == it["good"],
                     "len_good": it["len_good"], "len_bad": it["len_bad"]})
    summ = {}
    for m in MODELS:
        for c in ("plain", "polished", "terse"):
            rs = [x for x in rows if x["model"] == m and x["cond"] == c]
            both = sum(
                all(x["correct"] for x in rs if x["i"] == i)
                for i in {x["i"] for x in rs})
            summ[f"{m}|{c}"] = {
                "correct": sum(x["correct"] for x in rs), "of": len(rs),
                "both_orders": both, "pairs": len({x["i"] for x in rs}),
                "unparsed": sum(x["pick"] == "?" for x in rs)}
    for k, v in summ.items():
        print(k, v)
    out = {"summary": summ, "rows": rows, "cost_usd": round(cost, 4)}
    (HERE / "judge_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    run()
