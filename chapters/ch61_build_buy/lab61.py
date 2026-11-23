"""Lab 61: a vendor scorecard and a diligence decision.

Inputs: per-document rows for a product on the firm's own gold set
(here the cached P1 and P4 rows on Chapter 58's 120 messy documents,
standing in for two vendors' trial outputs) and the vendor's answers
to the diligence questions (ILLUSTRATIVE answers, written for the lab).
Writes lab61_results.json.
Run: python3 -m chapters.ch61_build_buy.lab61
"""
import json
import time
from pathlib import Path

from chapters.ch61_build_buy.eval_exp import PRODUCTS, rows_for
from chapters.ch56_economics.docs import build
from levy.procure.diligence import QUESTIONS, assess
from levy.procure.scorecard import card, compare, supports_claim

HERE = Path(__file__).parent

ANSWERS = {  # illustrative
    "VendorA": {"D01": "no", "D02": "yes", "D03": "yes", "D04": "partial",
                "E01": "yes", "E02": "partial", "E03": "yes",
                "C01": "yes", "C02": "no", "C03": "yes", "S01": "yes",
                "S02": "no", "M01": "partial", "M02": "no"},
    "VendorB": {"D01": "partial", "D02": "yes", "D03": "no",
                "E01": "yes", "E03": "partial", "C03": "yes", "S01": "yes",
                "M01": "yes"},
}


def main():
    t0 = time.time()
    docs = build(seed=5801, n=40, messy_share=1.0)
    out = {}
    for vendor, p in (("VendorA", "P1"), ("VendorB", "P4")):
        rows = rows_for(*PRODUCTS[p], docs, "L")
        c = card(rows)
        out[vendor] = {"stand_in": p, "card": c,
                       "claim95": supports_claim(c["right"], c["n"], 0.95),
                       "diligence": assess(ANSWERS[vendor]),
                       "rows": rows}
    a, b = out["VendorA"]["rows"], out["VendorB"]["rows"]
    res = {v: {k: x for k, x in d.items() if k != "rows"}
           for v, d in out.items()}
    res["paired"] = compare(a, b)
    res["questions"] = len(QUESTIONS)
    res["seconds"] = round(time.time() - t0, 2)
    (HERE / "lab61_results.json").write_text(json.dumps(res, indent=1))
    for v in ("VendorA", "VendorB"):
        c = res[v]["card"]
        print(v, c["right"], c["n"], round(c["rate"], 3),
              round(c["lo"], 3), "silent", c["silent"],
              res[v]["claim95"]["supported"], res[v]["diligence"])
    print(res["paired"], res["seconds"])


if __name__ == "__main__":
    main()
