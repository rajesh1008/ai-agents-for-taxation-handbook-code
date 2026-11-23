"""Lab 69: the book's last regression run.

Passes when (1) every Chapter 65 fault has an exposure verdict for 2026
and 2030 and the firm's own controls caught all seventeen, (2) no fault
moves away from the authority between 2026 and 2030, and (3) Chapter
5's decision rule still leaves a person deciding in every advice and
representation unit worth doing. No model calls. Writes
lab69_results.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import exposure_exp, work_exp

HERE = Path(__file__).parent
ORDER = {c: i for i, c in enumerate(exposure_exp.CLASSES)}


def main():
    ex = exposure_exp.main()
    wk = work_exp.main()
    backward = [r["fault"] for r in ex["rows"]
                if ORDER[r["y2030"]] > ORDER[r["y2026"]]]
    adv = {k: v for k, v in wk["by_layer"].items()
           if k in ("advice", "representation")}
    no_person = {k: sum(n for d, n in v.items()
                        if d not in ("agent+human", "leave"))
                 for k, v in adv.items()}
    res = {"faults": ex["n"], "firm_caught": ex["firm_caught"],
           "moved_away": backward, "advice_without_person": no_person,
           "share_person_of_worth": wk["share_person_of_worth"]}
    res["pass"] = (ex["n"] == ex["firm_caught"] == 17 and not backward
                   and not any(no_person.values()))
    print(json.dumps(res, indent=1))
    (HERE / "lab69_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    main()
