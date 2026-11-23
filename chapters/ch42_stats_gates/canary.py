"""The nightly canary (Chapter 42).

Runs desk v2, as deployed (Chapter 38's guard), on the fifty questions
once with a fresh sample tag, so the responses are new. It alerts when
the pass count falls below the 1st percentile of a binomial with the
pooled pass rate of the reference runs in runs_results.json: an event
that should happen about once in a hundred nights if nothing changed.
Run: python3 -m chapters.ch42_stats_gates.canary [--sample N]
"""
import datetime as dt
import json
import sys
from pathlib import Path

from scipy.stats import binom

HERE = Path(__file__).parent


def floor(ref_runs, n=50, q=0.01, key="pass_guard"):
    k = sum(sum(r[key].values()) for r in ref_runs)
    total = sum(len(r[key]) for r in ref_runs)
    return int(binom.ppf(q, n, k / total)), k / total


def main(argv=None):
    from chapters.ch42_stats_gates.runs import run_one
    from levy.llm.xai_tools import MODEL
    a = argv or sys.argv[1:]
    sample = int(a[a.index("--sample") + 1]) if "--sample" in a else \
        int(dt.date.today().strftime("%Y%m%d"))
    ref = [r for r in json.loads((HERE / "runs_results.json").read_text())
           if r["arm"] == "v2"]
    lo, rate = floor(ref)
    r = run_one("v2", sample, 0.7, MODEL)
    got = sum(r["pass_guard"].values())
    out = {"sample": sample, "passes": got, "floor": lo,
           "reference_rate": round(rate, 4), "alert": got < lo,
           "invented": sum(bool(v) for v in r["invented"].values()),
           "tokens": r["tokens"]}
    (HERE / "canary_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))
    return 1 if out["alert"] or out["invented"] else 0


if __name__ == "__main__":
    sys.exit(main())
