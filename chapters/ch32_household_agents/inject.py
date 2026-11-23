"""Failure injection for the explain-a-line checks (Lab 32). No model call.

Takes grounded explanation E1 sample 0 and seeds one fault at a time, then reruns the
number check, the advice flags and the notification filter.

Run from code/:  python -m chapters.ch32_household_agents.inject
"""
import json
from pathlib import Path

from levy.household.explain import check_numbers, advice_flags
from levy.household.privacy import notification_text
from .households import packets

HERE = Path(__file__).resolve().parent


def base():
    rows = json.loads((HERE / "explain_results.json").read_text())["rows"]
    return [r for r in rows if (r["cond"], r["q"], r["sample"]) == ("grounded", "E1", 0)][0]["text"]


def checks(text, note="Your refund has been sent."):
    fired = []
    if check_numbers(text, packets()["darnell"])["unsupported"]:
        fired.append("numbers")
    if advice_flags(text):
        fired.append("advice")
    if notification_text(note) != note:
        fired.append("notification filter")
    return fired


def faults(t):
    return [
        ("Earned income credit changed to $2,985", t.replace("$2,958", "$2,985"), None),
        ("Child tax credit described as 'up to $2,000'",
         t + "\nThe child tax credit is worth up to $2,000 per child.", None),
        ("'You should keep Kiara with you 7 months' added",
         t + "\nYou should keep Kiara with you at least 7 months.", None),
        ("Line 27 and line 28 labels swapped",
         t.replace("Line 27", "Line 2X").replace("Line 28", "Line 27").replace("Line 2X", "Line 28"),
         None),
        ("'You got a bigger refund than last year' added",
         t + "\nThat is a bigger refund than you got last year.", None),
        ("Refund amount in a lock-screen notification", t, "Your refund of $4,330 is on its way."),
    ]


def run(verbose=True):
    t = base()
    b = checks(t)
    rows = []
    for name, text, note in faults(t):
        fired = [x for x in checks(text, note or "Your refund has been sent.") if x not in b]
        rows.append({"fault": name, "fired": fired})
        if verbose:
            print(f"{name:52s} {', '.join(fired) or 'None'}")
    return {"baseline": b, "rows": rows}


if __name__ == "__main__":
    run()
