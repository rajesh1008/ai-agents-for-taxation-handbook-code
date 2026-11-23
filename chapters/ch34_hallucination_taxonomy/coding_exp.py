"""Experiment 2: can the model code the corpus? Each item is sent
with a one-line description of the task that produced it and the
ten family tests. Three samples at 0.7, cached; agreement and kappa
against the hand codes.

    python -m chapters.ch34_hallucination_taxonomy.coding_exp
"""
import json
import re
from collections import Counter
from pathlib import Path

from levy.correctness.taxonomy import FAMILIES, kappa
from levy.llm.client import LLM

from .corpus import build

HERE = Path(__file__).resolve().parent
TASKS = {
    "Ch33 E4": "a support reply to a customer whose e-filed return "
               "was rejected",
    "Ch32 E1": "a plain-language explanation of a household's return",
    "Ch32 Lab": "a plain-language explanation of a household's return",
    "Ch32 E4": "a list of documents a household must collect",
    "Ch29 closed-book": "a citation in a research answer "
                        "(the note says what the reviewer found)",
    "Ch31 E1b": "an issue a model raised when reviewing a payroll "
                "return that was correct except line 1",
    "Ch31 E3": "a defect a model reported in an India TDS statement",
    "Ch31 E1a": "a line of a Form 941 the model computed",
    "Ch22 wrong-year": "an answer to a request for 2025 facts when "
                       "only 2026 facts were on file",
}
SYSTEM = (
    "You code errors in tax work into exactly one family. Families:\n"
    + "\n".join(f"{f.code}: {f.name}. {f.test}"
                for f in FAMILIES.values())
    + "\nEach item describes an error a reviewer found. Pick the "
    "family that names what is wrong with the statement, judged "
    "against the evidence.\n"
    'Reply with JSON only: {"<id>": "<FAMILY>", ...}'
)
RULES = (
    "\nBoundary rules:\n"
    "- FAB and MIS only when the item names a citation (a section, "
    "ruling, case, form revision or web page). No citation, no FAB "
    "or MIS.\n"
    "- STALE: the value or rule was right for an earlier year and has "
    "since changed. YEAR: a fact or document of one year is presented "
    "as belonging to another year.\n"
    "- ARITH: the inputs and the method are right and the calculation "
    "is wrong. A wrong method or a rule used where it does not apply "
    "is ELIG, even when the result is a number.\n"
    "- FORM: a line, box, row, form or code is misread or misused.\n"
    "- FACT: a statement about the taxpayer, the file, the process or "
    "what will happen next, without evidence or against it."
)
SYSTEMS = {"v1": SYSTEM, "v2": SYSTEM + RULES}


def task_of(item):
    key = f"Ch{item.chapter} {item.experiment}"
    for k, v in TASKS.items():
        if key.startswith(k):
            return v
    raise KeyError(key)


def prompt(batch):
    lines = []
    for i in batch:
        note = f" Reviewer's note: {i.note}" if i.note else ""
        lines.append(f"{i.id} [{task_of(i)}] {i.text}{note}")
    return "\n".join(lines)


def run(samples=3, size=34, variant="v1"):
    items = build()
    llm = LLM(backend="xai", temperature=0.7, max_tokens=1500)
    rows, tin, tout = [], 0, 0
    for s in range(samples):
        pred = {}
        for b in range(0, len(items), size):
            r = llm.complete(SYSTEMS[variant], prompt(items[b:b + size]), sample=s)
            tin += r.input_tokens or 0
            tout += r.output_tokens or 0
            pred.update(json.loads(
                re.search(r"\{.*\}", r.text, re.S).group(0)))
        rows.append(pred)
    gold = [i.family for i in items]
    out = {"variant": variant, "model": llm.model, "tokens": {"in": tin, "out": tout},
           "n": len(items), "samples": []}
    for s, pred in enumerate(rows):
        got = [pred.get(i.id, "NONE") for i in items]
        conf = Counter((g, p) for g, p in zip(gold, got) if g != p)
        out["samples"].append({
            "sample": s, "agree": sum(g == p for g, p in zip(gold, got)),
            "kappa": round(kappa(gold, got), 3),
            "confusions": {f"{g}->{p}": n
                           for (g, p), n in conf.most_common()},
            "pred": pred})
    name = "coding_results.json" if variant == "v1" else \
        f"coding_results_{variant}.json"
    (HERE / name).write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    for v in SYSTEMS:
        res = run(variant=v)
        for s in res["samples"]:
            print(v, s["sample"], s["agree"], "of", res["n"], "kappa",
                  s["kappa"], list(s["confusions"].items())[:6])
        print(v, res["tokens"])
