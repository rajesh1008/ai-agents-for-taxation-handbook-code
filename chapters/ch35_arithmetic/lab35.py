"""Lab 35: the gate on Experiment 2's work_first answers, and
failure injection.

    python -m chapters.ch35_arithmetic.lab35
"""
import json
from pathlib import Path

from levy.arith.gate import gate

from .arith_exp import cases

HERE = Path(__file__).resolve().parent

INJECT = [
    # (name, text, engine, expect_pass)
    ("right", "Tax on $73,925 = $1,280 + $4,707 + $4,818 = $10,805\n"
              "TAX: $10,805", "10805", True),
    ("typo in final", "Tax = $1,280 + $4,707 + $4,818 = $10,805\n"
                      "TAX: $10,850", "10805", False),
    ("right final, bad working", "Tax = $1,280 + $4,707 + $4,818 = "
                                 "$10,905\nTAX: $10,805", "10805", False),
    ("cents stated", "TAX: $10,804.89", "10804.89", True),
    ("no final line", "The tax is about $10,800.", "10805", False),
    ("wrong base, consistent", "Tax = $5,995.50 + 0.22 × $21,899.50 = "
                               "$10,813.39\nTAX: $10,813", "10805", False),
]


def run():
    d = json.loads((HERE / "arith_results.json").read_text())
    gold = {c["id"]: c["gold"] for c in cases()}
    passed = wrong_passed = 0
    rows = [r for r in d["rows"] if r["fmt"] == "work_first"]
    for r in rows:
        v = gate(r["text"], gold[r["id"]])
        passed += v.passed
        wrong_passed += v.passed and v.stated != v.engine
    inj = []
    for name, text, eng, expect in INJECT:
        v = gate(text, eng)
        inj.append({"case": name, "passed": v.passed, "expected": expect,
                    "reasons": v.reasons})
    out = {"work_first": {"n": len(rows), "passed": passed,
                          "wrong_passed": wrong_passed},
           "injection": inj}
    (HERE / "lab35_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
