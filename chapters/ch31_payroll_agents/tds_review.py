"""Hand review of every defect the model listed in Experiment 3 (Form 140, Q1 2027-28).

Gold defects: D1 R07 rate, D2 R08 no PAN, D3 R11 invalid PAN, D4 aggregate for Sai
Electricals, D5 late May challan, D6 June challan short by Rs 2,000. Each model item is
labelled with the gold defect it finds, or FALSE (the row is right, or the reason is
wrong), or CONSEQ (a challan "short after corrections": a consequence of the model's own
proposed corrections, not a defect in the statement as it stands). Labels by Rohan,
26 July 2027, with his reasons where a label needs one.

Run from code/:  python -m chapters.ch31_payroll_agents.tds_review
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

LABELS = {
    0: ["FALSE", "D4", "D2", "D4", "D3", "D4", "D4", "CONSEQ", "CONSEQ", "CONSEQ"],
    1: ["FALSE", "FALSE", "D2", "FALSE", "FALSE", "FALSE", "CONSEQ", "CONSEQ", "CONSEQ"],
    2: ["FALSE", "D1", "D2", "FALSE", "D3", "FALSE", "FALSE", "CONSEQ", "CONSEQ"],
}
REASONS = {
    (0, 0): "R01 is Kaveri at 2% of Rs 1,20,000 = Rs 2,400: correct; the 1% row is R07",
    (1, 0): "same R01 confusion",
    (1, 1): "says R05 (Rs 25,000) exceeds Rs 30,000; it does not, and the aggregate is "
            "never mentioned, so the R05/R09/R12/R13 flags rest on a false reason",
    (2, 0): "Sai Electricals has a valid PAN (AXJPJ5518D); 'no PAN' is invented",
}


def summary():
    res = json.loads((HERE / "tds_results.json").read_text())["rows"]
    out = []
    for r in res:
        lab = LABELS[r["sample"]]
        assert len(lab) == len(r["defects"]), r["sample"]
        out.append({"sample": r["sample"], "items": len(lab),
                    "found": sorted({x for x in lab if x.startswith("D")}),
                    "false": lab.count("FALSE"), "conseq": lab.count("CONSEQ")})
    return out


if __name__ == "__main__":
    for row in summary():
        print(row)
