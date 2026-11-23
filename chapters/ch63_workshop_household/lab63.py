"""Lab 63: the Carters run.

The whole TY2026 year as one regression test the firm can run after any
release (Chapter 42's gate), in three tasks:
  A  run the year and list what needs a person (ATTN records)
  B  switch off the three controls this chapter adds and rerun the
     fifteen faults: which escape?
  C  close the box 14 gap with payroll's written confirmation and rerun
Writes lab63_results.json.
Run: python3 -m chapters.ch63_workshop_household.lab63
"""
import json
import time
from pathlib import Path

from levy.core.money import D
from levy.review.rsu_tie import rsu_tie, vest_income
from chapters.ch25_preparer.carters2026 import household
from . import year_run, faults_exp

HERE = Path(__file__).parent
NEW = ("RSU tie", "Estimated tax", "Prior-year roll-forward")


def run():
    t0 = time.perf_counter()
    y = year_run.run()
    a_ms = round((time.perf_counter() - t0) * 1000, 1)
    attn = [r["control"] for r in y["records"] if not r["ok"]]
    t0 = time.perf_counter()
    f = faults_exp.run()
    b_ms = round((time.perf_counter() - t0) * 1000, 1)
    escaped = [r["id"] for r in f["rows"]
               if not [k for k in r["caught_by"] if k not in NEW]]
    single = [r["id"] for r in f["rows"] if r["n"] == 1]
    h = household()
    before = [x.code for x in rsu_tie(h)]
    after = [x.code for x in rsu_tie(h, payroll_confirmed=vest_income(h))]
    wrong = [x.code for x in rsu_tie(h, payroll_confirmed=D("42100.00"))]
    out = {"A": {"records": len(y["records"]), "attention": attn,
                 "ms": a_ms},
           "B": {"faults": len(f["rows"]), "escaped_without_new": escaped,
                 "caught_by_one_control_only": single, "ms": b_ms},
           "C": {"before": before, "confirmed_43395": after,
                 "confirmed_42100": wrong}}
    (HERE / "lab63_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
