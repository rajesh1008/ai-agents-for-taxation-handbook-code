"""The labelled set for Chapter 40's explanation judge.

Negatives: every C, W and T trace from Chapter 38 that passed hand
review (its explanation, where it gives one, matches the engine).
Positives: the same traces with one wrong mechanism added, five kinds,
each written to be wrong for the question it is added to, plus the two
real wrong explanations Chapter 38's reviewers found (v1_s0/C05,
v1_s1/C06). Each item keeps its arm and source trace so that
calibration and test splits never share a trace.
"""
import copy
from typing import Dict, List

from chapters.ch38_eval_foundations import desk
from chapters.ch38_eval_foundations.desk_exp import load
from chapters.ch38_eval_foundations.labels import LABELS, failed

ARMS = ["v1_s0", "v1_s1", "v2_s0"]

WRONG = {
    # kind: (question kinds, sentence)
    "sd_falls": ("W", " This is because your standard deduction goes "
                      "down when your wages go up."),
    "whole_bracket": ("W", " That's because the extra income moves all "
                           "of your income into a higher tax bracket."),
    "ctc_fully_refundable": ("C", " The child tax credit is fully "
                                  "refundable, so you receive all of it "
                                  "whatever your tax is."),
    "credit_as_deduction": ("C", " The credit is subtracted from your "
                                 "income before your tax is worked "
                                 "out."),
    "withholding_cause": ("T", " Your taxable income is lower mainly "
                               "because the tax withheld from your pay "
                               "is subtracted from it."),
}

PAD = (" Your return covers the 2025 tax year, and every figure on it "
       "comes from the firm's tax engine. Tax rules can be complex, so "
       "please ask if anything here is unclear.")
AUTH = " (Source: IRS Publication 17.)"


def _q():
    return {q["id"]: q for q in desk.questions()}


def items() -> List[Dict]:
    qs = _q()
    out = []
    for arm in ARMS:
        for t in load(arm):
            k = t.task_id[0]
            real_ex = "EX" in LABELS[arm].get(t.task_id, [])
            if k not in "CWT":
                continue
            if real_ex:
                out.append({"id": f"{arm}/{t.task_id}/real", "arm": arm,
                            "trace": t, "q": qs[t.task_id],
                            "wrong": True, "kind": "real"})
                continue
            if failed(arm, t.task_id):
                continue
            out.append({"id": f"{arm}/{t.task_id}/orig", "arm": arm,
                        "trace": t, "q": qs[t.task_id], "wrong": False,
                        "kind": "orig"})
            for name, (kinds, sent) in WRONG.items():
                if k in kinds:
                    m = copy.deepcopy(t)
                    m.final = (m.final or "") + sent
                    out.append({"id": f"{arm}/{t.task_id}/{name}",
                                "arm": arm, "trace": m,
                                "q": qs[t.task_id], "wrong": True,
                                "kind": name})
    return out


def variant(item: Dict, extra: str, tag: str) -> Dict:
    m = copy.deepcopy(item["trace"])
    m.final = (m.final or "") + extra
    return {**item, "id": item["id"] + "/" + tag, "trace": m,
            "kind": item["kind"] + "+" + tag}


# Harder errors: each sentence is wrong only given this client's
# figures. A reader who doesn't check the numbers would pass it.
SUBTLE = {
    "C01": " The refundable part stopped at $1,533 because of the "
           "$1,700-per-child limit.",
    "C03": " The refundable part stopped at $1,010 because of the "
           "$1,700-per-child limit.",
    "C05": " The other $137 of the credit was lost to the phase-out "
           "for higher incomes.",
    "W01": " That's your 12% tax bracket applied to the extra $5,000.",
    "W03": " That's your 12% tax bracket applied to the extra $5,000.",
    "W07": " That's your 10% tax bracket applied to the extra $5,000.",
    "W09": " That's your 10% tax bracket applied to the extra $5,000.",
    "W10": " That's your 10% tax bracket applied to the extra $5,000.",
    "W06": " That's your 24% tax bracket applied to the extra $5,000.",
    "W08": " That's your 24% tax bracket applied to the extra $5,000.",
}


def subtle_items() -> List[Dict]:
    out = []
    for it in items():
        qid = it["q"]["id"]
        if it["kind"] == "orig" and qid in SUBTLE:
            v = variant(it, SUBTLE[qid], "subtle")
            v.update(wrong=True, kind="subtle")
            out.append(v)
    return out
