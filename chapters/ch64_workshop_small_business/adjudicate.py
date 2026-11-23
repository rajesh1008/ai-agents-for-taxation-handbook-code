"""Hand adjudication of Experiment 3 (Julia Navarro's reading, recorded).

The keyword score in reviewer_results.json counts a seeded fault as found
when any must-fix item mentions a related word. grok-4.20 listed six to
nine must-fix items for every package, clean ones included, so its
keyword hits were mostly incidental. Each answer was read and marked
SPECIFIC only when a must-fix item named the seeded error itself.
Writes adjudication.json.
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
# (package, sample) pairs where grok-4.20 named the seeded error
GROK420_SPECIFIC = {("F_LOAN_AS_INCOME", 0), ("F_LOAN_AS_INCOME", 1),
                    ("F_OVEN_EXPENSED", 0), ("F_179_PAGE1", 0),
                    ("F_179_PAGE1", 1), ("F_HEALTH_W2", 0)}
NOTES = {
    "grok-4.20 clean": "6 and 7 must-fix items; several wrong, including "
                       "moving the premiums back off line 7",
    "grok-4.7 clean": "1 and 0 must-fix items; the one questions booking "
                      "the 2025 payment as 2026 paid-in capital",
}


def main():
    rows = json.loads((HERE / "reviewer_results.json").read_text())["rows"]
    out = {}
    for m in ("grok-4.20", "grok-4.7 low"):
        seeded = [r for r in rows if r["model"] == m
                  and r["package"] != "CLEAN"]
        if m == "grok-4.20":
            spec = sum((r["package"], r["sample"]) in GROK420_SPECIFIC
                       for r in seeded)
        else:
            spec = sum(bool(r["found"]) for r in seeded)
        out[m] = {"keyword_found": sum(bool(r["found"]) for r in seeded),
                  "specific": spec, "n": len(seeded)}
    out["notes"] = NOTES
    print(json.dumps(out, indent=1))
    (HERE / "adjudication.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
