"""Chapter 2 lab: rescore cached Levy v0 drafts against gold answers.

  python -m chapters.ch02_levy_v0.lab               # normal gold
  python -m chapters.ch02_levy_v0.lab --inject-pre-act-law

The injection rebuilds gold answers with the standard deduction and
CTC amounts as they stood BEFORE the July 2025 act (Rev. Proc.
2024-40: 15,000 / 30,000 / 22,500; CTC 2,000), then rescores the
same cached drafts. No model is called. It shows how a stale gold
set can make a wrong system look better.
"""
import argparse, json
from pathlib import Path
from unittest import mock
from levy.core.models import TaxpayerCase, FilingStatus as FS
from levy.core.money import D
from levy.rules import ty2025
from levy.evals.scoring import score_one, aggregate

REP = Path(__file__).resolve().parents[2] / "evals" / "reports"
DATA = Path(__file__).resolve().parents[2] / "evals" / "datasets"
PRE_ACT_STD = {FS.SINGLE: D(15000), FS.MFS: D(15000),
               FS.MFJ: D(30000), FS.QSS: D(30000),
               FS.HOH: D(22500)}


def gold_for(case_input, pre_act):
    c = TaxpayerCase.from_dict(case_input)
    if not pre_act:
        return ty2025.compute(c).as_fields()
    with mock.patch.dict(ty2025.STANDARD_DEDUCTION, PRE_ACT_STD), \
         mock.patch.object(ty2025, "CTC_PER_CHILD", D(2000)):
        return ty2025.compute(c).as_fields()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inject-pre-act-law", action="store_true")
    ap.add_argument("--report", default="ch02_v0_claude-haiku-4-5")
    a = ap.parse_args()
    rows = json.loads((REP / f"{a.report}.json").read_text())["rows"]
    scored = []
    for r in rows:
        inp = json.loads((DATA / "ashgrove51" /
                          f"{r['case_id']}.json").read_text())["input"]
        gold = gold_for(inp, a.inject_pre_act_law)
        scored.append(score_one(r["pred"], gold))
    print(json.dumps(aggregate(scored), indent=1))


if __name__ == "__main__":
    main()
