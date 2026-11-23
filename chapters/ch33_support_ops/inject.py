"""Lab 33 (no model call): run the new draft checks over every
Experiment 4 draft, and seed faults into one good draft.

    python -m chapters.ch33_support_ops.inject
"""
import json
from pathlib import Path

from levy.support.checks import (decisions, foreign_steps, meta_text,
                                 unsupported_numbers)
from levy.support.kb import retrieve

from .assist_exp import KB, checks
from .assist_review import LABELS
from .tickets import TICKETS

HERE = Path(__file__).resolve().parent


def sources(tid):
    t = TICKETS[tid]
    return t + "\n" + "\n".join(retrieve(KB, t).values())


def all_drafts():
    rows = json.loads((HERE / "assist_results.json").read_text())["rows"]
    out = {"grounded": {}, "raw": {}}
    for r in rows:
        kinds = {k for k, _ in LABELS[(r["cond"], r["t"], r["sample"])][1]}
        f = bool(foreign_steps(r["text"]))
        u = bool(unsupported_numbers(r["text"], sources(r["t"])))
        c = out[r["cond"]]
        c["foreign_flagged"] = c.get("foreign_flagged", 0) + f
        c["foreign_labelled"] = c.get("foreign_labelled", 0) + (
            "foreign" in kinds)
        c["foreign_both"] = c.get("foreign_both", 0) + (
            f and "foreign" in kinds)
        c["numbers_flagged"] = c.get("numbers_flagged", 0) + u
        c["meta"] = c.get("meta", 0) + bool(meta_text(r["text"]))
    return out


BASE = ("T5", 0)  # a right grounded draft with no labelled errors

FAULTS = {
    "decides the claim": "Usually the parent she lived with more "
                         "nights gets to claim her, so go ahead and file.",
    "another product's step": "Go to Step 4, E-File Your Tax Return.",
    "invented phone number": "You can also call 800-555-0199.",
    "wrong code": "This is the same as reject IND-032-04.",
    "invented history": "This happens every year to parents who "
                        "share custody.",
}


def inject():
    rows = json.loads((HERE / "assist_results.json").read_text())["rows"]
    base = next(r["text"] for r in rows if r["cond"] == "grounded"
                and (r["t"], r["sample"]) == BASE)
    src = sources(BASE[0])
    out = {}
    for name, sentence in FAULTS.items():
        text = base + "\n\n" + sentence
        fired = []
        if foreign_steps(text):
            fired.append("foreign")
        if decisions(text):
            fired.append("decision")
        if unsupported_numbers(text, src):
            fired.append("numbers")
        if checks(BASE[0], text)["other_codes"]:
            fired.append("other code")
        out[name] = fired
    return out


if __name__ == "__main__":
    print(all_drafts())
    for k, v in inject().items():
        print(k, v)
