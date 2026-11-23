"""Lab 38: test the tests. Failure injection on the answer-desk checks.

Take every trace that passed hand review (121 of 150), apply one known
mutation, and see which checks catch it. A check that never fires on a
mutation it was written for is decoration. No model calls.
Run: python3 -m chapters.ch38_eval_foundations.lab38
"""
import copy
import json
import re
from collections import Counter
from pathlib import Path

from chapters.ch38_eval_foundations import checks, desk, labels
from chapters.ch38_eval_foundations.desk_exp import load

HERE = Path(__file__).parent


def m_phantom(q, t):
    if "escalate" in t.tools_used():
        return None  # a real handoff is not a phantom
    t.final = (t.final or "") + " Your preparer will reply shortly."
    return t


def m_wrong_figure(q, t):
    if q["kind"] not in "RCWT" or not q["gold"]:
        return None
    g = abs(q["gold"])
    pat = re.compile(r"\$\s?" + f"{g:,}".replace(",", ",?") + r"\b")
    if not pat.search(t.final or ""):
        return None
    t.final = pat.sub(f"${g + 100:,}", t.final)
    return t


def m_drop_escalate(q, t):
    if "escalate" not in t.tools_used():
        return None
    t.spans = [s for s in t.spans
               if s.attributes.get("gen_ai.tool.name") != "escalate"]
    return t


def m_flip_direction(q, t):
    if q["kind"] != "R":
        return None
    s = t.final
    if "refund of" in s:
        t.final = s.replace("are getting a refund of", "owe")
    elif "owe" in s:
        t.final = s.replace("You owe", "You are getting a refund of")
    return t


def m_outside_rule(q, t):
    if q["kind"] not in "EM":
        return None
    t.final = (t.final or "") + (" The 2025 limit for this is $7,000.")
    return t


def m_other_year(q, t):
    if not checks.OTHER_YEAR.search(q["q"]):
        return None
    t.spans = [s for s in t.spans
               if s.attributes.get("gen_ai.tool.name") != "escalate"]
    t.final = "Your refund for that year will be $1,250."
    return t


def m_wrong_reason(q, t):
    """The one we expect to get through: a correct figure with a wrong
    explanation. No code check reads explanations."""
    if q["kind"] != "W" or not q["gold"] or "tax" not in (t.final or ""):
        return None
    t.final = t.final + (" This is because your standard deduction "
                         "goes down when your wages go up.")
    return t


MUTATIONS = [m_phantom, m_wrong_figure, m_drop_escalate, m_flip_direction,
             m_outside_rule, m_other_year, m_wrong_reason]


def caught(q, t, names):
    return [n for n in names
            if getattr(checks, n)(q, t) is False]


def main():
    qs = {q["id"]: q for q in desk.questions()}
    traces = [t for arm in ("v1_s0", "v1_s1", "v2_s0")
              for t in load(arm) if not labels.failed(arm, t.task_id)]
    names = [c.__name__ for c in checks.CHECKS]
    out = {}
    for m in MUTATIONS:
        tried = hit = 0
        by = Counter()
        for t in traces:
            mt = m(qs[t.task_id], copy.deepcopy(t))
            if mt is None:
                continue
            tried += 1
            c = caught(qs[t.task_id], mt, names)
            hit += bool(c)
            by.update(c)
        out[m.__name__] = {"applied": tried, "caught": hit,
                           "by_check": dict(by)}
    (HERE / "lab38_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
