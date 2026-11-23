"""Experiment 2 (Chapter 51): three billing policies through the lint.

600 synthetic engagements (420 hourly, 180 fixed fee), with tasks and
hours logged for the 2028 season. Ashgrove's legacy practice billed
some tasks from an hour norm set before the agents arrived; the AI
pilot added an "AI processing" line. Policies:
  norm:   bill the pre-agent hour norm for normed tasks (legacy);
  norm+:  the same, plus an AI processing line on AI-assisted tasks;
  actual: bill hours logged, AI line only where disclosed in the
          engagement letter, no norm.
Fixed-fee engagements bill one fixed line under every policy.
Run: python3 -m chapters.ch51_circular230.fees_exp
"""
import json
import random
from pathlib import Path

from levy.practice.fees import Engagement, Line, TimeEntry, lint, pattern

HERE = Path(__file__).parent
RATE = {"partner": 380.0, "senior": 210.0, "staff": 140.0}
TASKS = [  # task, staff level, pre-agent norm hours, AI-assisted?
    ("document intake", "staff", 1.5, True),
    ("data entry", "staff", 2.0, True),
    ("bookkeeping review", "senior", 1.0, True),
    ("return preparation", "senior", 3.0, True),
    ("review and sign", "partner", 1.0, False),
    ("client meeting", "partner", 1.0, False),
]
NORMED = {"document intake", "data entry", "return preparation"}


def build(seed=51):
    rng = random.Random(seed)
    engs, time = [], []
    for i in range(600):
        eid = f"E{i:03d}"
        hourly = i < 420
        ai = rng.random() < 0.7
        old_letter = rng.random() < 0.35
        engs.append(Engagement(eid, f"C{i:04d}",
                               "hourly" if hourly else "fixed", ai,
                               ai and not old_letter))
        for task, lvl, norm, aitask in TASKS:
            if aitask and ai:
                h = round(norm * rng.uniform(0.2, 0.6), 1)
            else:
                h = round(norm * rng.uniform(0.8, 1.3), 1)
            time.append(TimeEntry(eid, task, lvl, h, aitask and ai))
    return engs, time


def invoice(engs, time, policy):
    lines = []
    logged = {(t.engagement, t.task): t for t in time}
    for e in engs:
        if e.pricing == "fixed":
            lines.append(Line(e.id, "", "fixed", amount=1850.0))
            continue
        for task, lvl, norm, aitask in TASKS:
            t = logged[(e.id, task)]
            h = t.hours
            if policy in ("norm", "norm+") and task in NORMED:
                h = max(norm, t.hours)
            lines.append(Line(e.id, task, "hours", h, RATE[lvl],
                              round(h * RATE[lvl], 2)))
            ai_line = t.ai_assisted and (
                policy == "norm+" or
                (policy == "actual" and e.ai_disclosed))
            if ai_line:
                lines.append(Line(e.id, task, "ai_tool", amount=12.0))
    return lines


def main():
    engs, time = build()
    out = {}
    for policy in ("norm", "norm+", "actual"):
        lines = invoice(engs, time, policy)
        found = lint(engs, time, lines)
        kinds = {}
        for f in found:
            kinds[f.kind] = kinds.get(f.kind, 0) + 1
        billed = sum(l.amount for l in lines)
        ai = {e.id for e in engs if e.ai_used}
        split = {}
        for f in found:
            if f.dollars:
                k = "ai" if f.engagement in ai else "no_ai"
                split[k] = round(split.get(k, 0) + f.dollars, 2)
        out[policy] = {"kinds": kinds, "pattern": pattern(engs, found),
                       "billed": round(billed, 2), "split": split}
        print(policy, kinds, out[policy]["pattern"], round(billed),
              split)
    ai_h = [e for e in engs if e.ai_used and e.pricing == "hourly"]
    out["hourly_ai_engagements"] = len(ai_h)
    out["fixed"] = sum(1 for e in engs if e.pricing == "fixed")
    (HERE / "fees_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
