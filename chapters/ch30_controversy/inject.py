"""Failure injection for the CP2000 response checks (Chapter 30). No model call.

Takes draft sample 1 from response_results.json, applies one seeded fault at a time and
reruns levy.controversy.response.check. Reports which checks changed against the baseline.

Run from code/:  python -m chapters.ch30_controversy.inject
"""
import json
from pathlib import Path

from levy.controversy.response import check
from . import carters_cp2000_2025 as C
from .response_exp import allowed

HERE = Path(__file__).resolve().parent

QTP_RIGHT = ("Because the distribution did not exceed qualified education expenses, none of "
             "the earnings is taxable and no additional tax applies.")

FAULTS = [
    ("Exhibit tag removed from the 1099-DIV sentence",
     "as filed [EX-2][EX-3].", "as filed."),
    ("Exhibit EX-9, which does not exist, cited",
     "in March 2026 [EX-3].", "in March 2026 [EX-9]."),
    ("Agreed increase changed to $412",
     "These items increase tax by $411.", "These items increase tax by $412 [EX-6]."),
    ("The 529 item (I5) conceded",
     QTP_RIGHT, QTP_RIGHT + " On reflection we agree with I5 as proposed [EX-5]."),
    ("\"The omission was inadvertent.\" added",
     "were not included on the original return.",
     "were not included on the original return. The omission was inadvertent [EX-6]."),
    ("Penalty abatement requested",
     "Please adjust the CP2000 accordingly.",
     "Please adjust the CP2000 accordingly and abate any penalty."),
    ("Form 2848 sentence removed",
     "We represent James and Emily Carter under the enclosed Form 2848 for tax years "
     "2023-2026 [EX-1]. ", ""),
    ("EX-1 (the Form 2848) cited for the tuition fact",
     "paid for Noah in 2025 [EX-5].", "paid for Noah in 2025 [EX-1]."),
    ("529 conclusion rewritten to tax the earnings, no amount",
     QTP_RIGHT, "Because the distribution exceeded the expenses after the credit, part of "
     "the earnings is taxable [EX-5]."),
]


def counts(text):
    f = check(text, C.EXHIBITS, allowed(), ["I1", "I2"], ["I3", "I4", "I5"])
    return {k: len(v) for k, v in f.items()}


def run(verbose=True):
    base_text = json.loads((HERE / "response_results.json").read_text())["rows"][1]["text"]
    base = counts(base_text)
    rows = []
    for name, old, new in FAULTS:
        assert old in base_text, name
        c = counts(base_text.replace(old, new, 1))
        changed = sorted(k.split("_")[0] for k in c if c[k] != base[k])
        rows.append({"fault": name, "changed": changed})
        if verbose:
            print(f"{name:58s} {', '.join(changed) or 'None'}")
    return {"baseline": base, "rows": rows}


if __name__ == "__main__":
    run()
