"""Lab 68: the hiring assessments as a regression run.

Passes when (1) the reference solution scores 16 of 16 on the hidden
cases and the do-nothing function 8 of 16, (2) every recorded model
answer to the take-home passed 15 hidden cases and failed H16, (3) the
recorded judge results show the non-reasoning judge right on both
orders for fewer than half the polished pairs, and (4) the question
bank parses at least 679 questions. No model calls. Writes
lab68_results.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from .qa_bank import bank
from .takehome import grade, reference_review

HERE = Path(__file__).parent


def main():
    ref = grade(reference_review)
    nothing = grade(lambda r: [])
    th = json.loads((HERE / "takehome_results.json").read_text())
    jd = json.loads((HERE / "judge_results.json").read_text())
    models = [(r["model"], r["result"].get("hidden"),
               r["result"].get("hidden_failed")) for r in th["rows"]]
    pol = jd["summary"]["grok-4.20|polished"]
    res = {"reference": ref["hidden"], "do_nothing": nothing["hidden"],
           "model_answers": models,
           "polished_both_orders": [pol["both_orders"], pol["pairs"]],
           "bank": len(bank())}
    res["pass"] = (ref["hidden"] == 16 and nothing["hidden"] == 8
                   and all(h == 15 and f == ["H16"] for _, h, f in models)
                   and pol["both_orders"] * 2 < pol["pairs"]
                   and res["bank"] >= 679)
    print(json.dumps(res, indent=1))
    (HERE / "lab68_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    main()
