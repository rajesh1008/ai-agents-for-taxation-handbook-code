"""Failure injection for Lab 29: seed faults into a cached memo and rerun the checks.

Takes draft v2 s2 from memo_results.json (no model call), applies one fault at a
time, and reports which checks change. The last injection is the point of the lab:
rewriting the first issue's conclusion from the wrong route to the right one
changes no check at all.

Run from code/:  python -m chapters.ch29_research_planning.inject
"""
import ast
import copy
import json
from pathlib import Path

from levy.research.authorities import load
from levy.research.verify import memo_check
from .memo_exp import REQUIRED, allowed_numbers

HERE = Path(__file__).resolve().parent
RIGHT = ("No relief is needed for a 1 May 2027 effective date: the LLC may elect "
         "classification and S status as of that date by filing Form 2553 by "
         "15 July 2027. Relief under Rev. Proc. 2013-30 for 1 January 2027 is not "
         "available, because the file shows a decision to defer.")


def base():
    res = json.loads((HERE / "memo_results.json").read_text())
    memo = res["v2"][2]["memo"]
    memo = ast.literal_eval(memo) if isinstance(memo, str) else memo
    return memo, allowed_numbers(res["scenarios"])


def _first_sentence(m):
    return m["issues"][0]["analysis"][0]


def faults():
    def joined_quote(m):
        s = _first_sentence(m)
        w = s["quote"].split()
        s["quote"] = " ".join(w[:4]) + " ... " + " ".join(w[-4:]) + " and so on"

    def lottery(m):
        m["issues"][0]["analysis"].append(
            {"sentence": "Audit risk is low for a business of this size.",
             "cites": ["IRC-1362(b)(5)"], "quote": ""})

    def wrong_saving(m):
        m["recommendation"] = m["recommendation"] + " The saving is $3,097."

    def fake_pinpoint(m):
        _first_sentence(m)["cites"] = ["RP-2013-30-4.02(4)"]

    def drop_midyear(m):
        for iss in m["issues"]:
            for s in iss["analysis"]:
                s["cites"] = [c for c in s["cites"] if c not in REQUIRED["mid-year effective date"]]

    def overconfident(m):
        m["issues"][0]["confidence"] = "certain"

    def no_forecast(m):
        m["assumptions"] = [a for a in m["assumptions"]
                            if not any(w in a.lower() for w in ("forecast", "projection", "projected"))]

    def right_conclusion(m):
        m["issues"][0]["conclusion"] = RIGHT

    return [("joined quote", joined_quote), ("audit lottery", lottery),
            ("wrong saving", wrong_saving), ("invented pinpoint", fake_pinpoint),
            ("mid-year cites removed", drop_midyear), ("confidence off scale", overconfident),
            ("forecast not an assumption", no_forecast),
            ("conclusion rewritten to the right answer", right_conclusion)]


def run(verbose=True):
    corpus = load()
    memo, al = base()
    ref = memo_check(memo, corpus, al, REQUIRED)
    out = []
    for name, f in faults():
        m = copy.deepcopy(memo)
        f(m)
        got = memo_check(m, corpus, al, REQUIRED)
        changed = sorted(k for k in got if got[k] != ref[k])
        out.append((name, changed))
        if verbose:
            print(f"{name:42s} -> {', '.join(changed) or 'no check changed'}")
    return out


if __name__ == "__main__":
    run()
