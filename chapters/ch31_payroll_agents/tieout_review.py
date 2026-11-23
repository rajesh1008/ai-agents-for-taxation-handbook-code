"""Hand review of every issue the model raised in Experiment 1b (the 941 tie-out).

The provider's draft agrees with Levy's engine on every line except line 1 (9 against
8). The three real findings are: LINE1 (line 1 overstated), LATE (May's deposit made
17 June, due 15 June) and GL (Tomás's 28 May wages posted to owner draws). Every other
issue is labelled FALSE (the line it questions is correct) or NOTE (not an error, but a
fair question for a person). Labels by Owen, 26 July 2027; the reasons are his.

Run from code/:  python -m chapters.ch31_payroll_agents.tieout_review
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

LABELS = {
    0: ["LINE1", "FALSE", "FALSE", "FALSE", "FALSE", "FALSE", "GL", "GL", "FALSE"],
    1: ["GL", "FALSE", "FALSE", "FALSE", "FALSE", "FALSE", "FALSE", "FALSE", "FALSE", "GL",
        "FALSE", "FALSE"],
    2: ["LINE1", "FALSE", "FALSE", "FALSE", "FALSE", "FALSE", "FALSE", "FALSE", "FALSE",
        "GL", "FALSE", "NOTE"],
}
REASONS = {
    (1, 1): "says line 1 should be 9 and the draft's 9 is right: it is not",
    (2, 1): "invents 'out-of-quarter officer payments'; all three are in Q2",
    (2, 3): "says officer pay was omitted from 5a; it is included",
    (2, 10): "calls the 28 May and 11 June checks duplicates for one period; they cover "
             "9-22 May and 23 May-5 June",
    (2, 11): "salary from 9 May, not 1 May: a fair question about the first week of S "
             "status, not a filing error",
}


def summary():
    res = json.loads((HERE / "exp941_results.json").read_text())["tieout"]
    out = []
    for r in res:
        lab = LABELS[r["sample"]]
        assert len(lab) == len(r["issues"]), r["sample"]
        out.append({"sample": r["sample"], "issues": len(lab),
                    "found": sorted({x for x in lab if x in ("LINE1", "LATE", "GL")}),
                    "false": lab.count("FALSE"), "note": lab.count("NOTE")})
    return out


if __name__ == "__main__":
    for row in summary():
        print(row)
