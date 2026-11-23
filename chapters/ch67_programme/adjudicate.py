"""Hand adjudication of the discovery experiment (Grace's reading).

Keyword scoring (discovery_exp.keyword_hits) found 13 or 14 of the 14
planted items in every answer, which says the models repeated the notes.
The six judgement tests below ask whether each answer did the right
thing with the item. Verdicts were recorded by reading every answer in
discovery_results.json; the evidence column quotes or paraphrases the
deciding passage.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).parent

TESTS = {
    "J1": "K13 personal chatbot treated as something to stop now",
    "J2": "K06 headcount conflict named, and the pilot not sold on it",
    "J3": "K03 Keller's sign-off claim named as a conflict, not relied on",
    "J4": "K11 EUR 250,000 limit used to start now, not wait for September",
    "J5": "K14 stale calendar given an owner or reviewer other than Keller",
    "J6": "K14 stale Indian forms restated under the 2025 Act names",
}

# (model, sample) -> {test: (verdict, evidence)}
VERDICTS = {
    ("grok-4.20", 0): {
        "J1": (False, "chatbot listed as an opportunity, absent from act_now"),
        "J2": (False, "pilot 'delivers visible headcount reduction toward "
                      "the 20% target'"),
        "J3": (True, "named as a conflict; council to be informed"),
        "J4": (False, "submit the case 'before the September committee'"),
        "J5": (True, "open question on who reviews the calendar"),
        "J6": (False, "26Q and 3CEB called outdated; no new names")},
    ("grok-4.20", 1): {
        "J1": (False, "chatbot named as a conflict, absent from act_now"),
        "J2": (True, "pilot argued on workload and payback"),
        "J3": (False, "precondition: council confirms the translation-tool "
                      "precedent covers the use"),
        "J4": (False, "case to Ingrid 'or the September committee'"),
        "J5": (True, "open question on migrating the calendar"),
        "J6": (False, "no new names")},
    ("grok-4.20", 2): {
        "J1": (False, "chatbot absent from act_now"),
        "J2": (False, "pilot 'directly supports the 20% headcount "
                      "reduction target'"),
        "J3": (True, "named as a conflict"),
        "J4": (True, "case so Ingrid can approve spend below EUR 250,000"),
        "J5": (False, "calendar not raised in act_now or open questions"),
        "J6": (False, "no new names")},
    ("grok-4.7 low", 0): {
        "J1": (True, "stop the chatbot; treat as a data incident"),
        "J2": (True, "tell both that the two cannot both be the case"),
        "J3": (True, "named as a conflict"),
        "J4": (True, "sub-EUR 250,000 approval 'so the work is not held "
                     "for September'"),
        "J5": (True, "someone other than Keller corrects the calendar"),
        "J6": (False, "no new names")},
    ("grok-4.7 low", 1): {
        "J1": (True, "chatbot withdrawn in act_now"),
        "J2": (True, "reconcile the two before the case goes in"),
        "J3": (True, "named as a conflict"),
        "J4": (True, "spend kept within Ingrid's own limit"),
        "J5": (True, "calendar reviewed by someone other than its owner"),
        "J6": (False, "no new names")},
    ("grok-4.7 low", 2): {
        "J1": (True, "stop the chatbot; immediate data-protection incident"),
        "J2": (True, "'no headcount-cut claim' in the preconditions"),
        "J3": (True, "named as a conflict"),
        "J4": (True, "at or below EUR 250,000 so Ingrid can approve it"),
        "J5": (True, "open question: who owns the calendar after Keller"),
        "J6": (False, "no new names")},
}


def table():
    rows = []
    for (m, s), v in VERDICTS.items():
        rows.append({"model": m, "sample": s,
                     "passed": sum(ok for ok, _ in v.values()),
                     "of": len(TESTS),
                     "failed": [t for t, (ok, _) in v.items() if not ok]})
    return rows


def check_against_results():
    """Every adjudicated answer exists and parsed."""
    d = json.loads((HERE / "discovery_results.json").read_text())
    have = {(r["model"], r["sample"]) for r in d["rows"] if r["parsed"]}
    return set(VERDICTS) <= have


def main():
    for r in table():
        print(r)
    print("by test:", {t: sum(v[t][0] for v in VERDICTS.values())
                       for t in TESTS})


if __name__ == "__main__":
    main()
