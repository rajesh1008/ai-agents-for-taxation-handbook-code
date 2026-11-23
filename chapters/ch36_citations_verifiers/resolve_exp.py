"""Experiment 1: resolve Chapter 29's closed-book citations (Chapter 36).

The 32 citations Chapter 29 reviewed by hand (A/B/C/U) go through the
resolver. The Chapter 14 parser (levy.corpus.cite) reads the same
strings for comparison: it was written for statutes and regulations
and has no rule for Circular 230 or for a revenue procedure's section.

    python -m chapters.ch36_citations_verifiers.resolve_exp
"""
import json
from collections import Counter
from pathlib import Path

from levy.corpus import cite as ch14
from levy.verify.resolver import resolve
from chapters.ch29_research_planning.closed_cite_review import REVIEW

HERE = Path(__file__).resolve().parent


def ch14_reading(s):
    try:
        c = ch14.parse(s)
    except Exception as e:             # noqa: BLE001 - record any failure
        return f"error: {type(e).__name__}"
    return c.id


def run(verbose=True):
    rows = []
    for q, items in REVIEW.items():
        for c, cat, note in items:
            r = resolve(c)
            rows.append({"q": q, "cite": c, "hand": cat, "status": r.status,
                         "pin": list(r.pin), "note": r.note,
                         "ch14": ch14_reading(c)})
    conf = Counter(f"{r['hand']}:{r['status']}" for r in rows)
    misread = [r for r in rows if "Circular 230" in r["cite"]
               or ("Rev. Proc." in r["cite"] and "§" in r["cite"])]
    res = {"rows": rows, "confusion": dict(sorted(conf.items())),
           "stopped": sum(r["status"] != "RESOLVED" for r in rows),
           "c_stopped": sum(r["hand"] == "C" and r["status"] != "RESOLVED"
                            for r in rows),
           "u_stopped": sum(r["hand"] == "U" and r["status"] != "RESOLVED"
                            for r in rows),
           "ch14_misread": [(r["cite"], r["ch14"]) for r in misread]}
    (HERE / "resolve_results.json").write_text(json.dumps(res, indent=1,
                                                           ensure_ascii=False))
    if verbose:
        print(json.dumps({k: v for k, v in res.items() if k != "rows"},
                         indent=1, ensure_ascii=False))
    return res


if __name__ == "__main__":
    run()
