"""Lab 67: the programme case as a regression run.

Passes when (1) the first-pilot rules exclude every blocked candidate
and pick P02 from the workshop scores, (2) no candidate outside P01,
P02, P03, P04 and P05 is ever first under 10,000 perturbed draws,
(3) the hours-only case does not pay back within 36 months and frees
fewer full-time equivalents than the CFO's twenty per cent, and
(4) every adjudicated discovery answer exists in the results file.
No model calls. Writes lab67_results.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import adjudicate, case_exp, pilot_exp
from .pilots import CANDIDATES, eligible

HERE = Path(__file__).parent


def main():
    blocked = [c.op.id for c in CANDIDATES if c.blockers]
    leaks = [i for i in blocked
             if all(eligible(next(c for c in CANDIDATES
                                  if c.op.id == i)).values())]
    p = pilot_exp.main()
    s = case_exp.summary()
    res = {"blocked": blocked, "blocked_but_eligible": leaks,
           "pick": p["pick"], "p_first": p["p_first"],
           "hours_only_payback": s["payback_month"],
           "fte_freed": s["fte"], "cfo_target_fte": s["cfo_target_fte"],
           "adjudication_complete": adjudicate.check_against_results()}
    res["pass"] = (not leaks and p["pick"] == "P02"
                   and set(p["p_first"]) <= {"P01", "P02", "P03", "P04",
                                             "P05"}
                   and s["payback_month"] is None
                   and s["fte"] < s["cfo_target_fte"]
                   and res["adjudication_complete"])
    print(json.dumps(res, indent=1))
    (HERE / "lab67_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    main()
