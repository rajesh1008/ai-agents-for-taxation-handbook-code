"""Experiment 2 (Chapter 55): the eight vendors reviewed.
Run: python3 -m chapters.ch55_trust_pack.vendor_exp
"""
import json
from pathlib import Path

from chapters.ch55_trust_pack.vendors import VENDORS
from levy.trust.vendor import decision, review

HERE = Path(__file__).parent


def main():
    rows = []
    for v in VENDORS:
        f = review(v)
        rows.append({"key": v.key, "name": v.name,
                     "classes": sorted(v.classes),
                     "decision": decision(f),
                     "findings": [[x.term, x.kind, x.source, x.detail]
                                  for x in f]})
        print(v.key, v.name, decision(f),
              [(x.term, x.kind, x.detail) for x in f])
    out = {"rows": rows, "decisions": {d: sum(
        1 for r in rows if r["decision"] == d)
        for d in ("approve", "conditional", "hold")},
        "findings": sum(len(r["findings"]) for r in rows)}
    (HERE / "vendor_results.json").write_text(json.dumps(out, indent=1))
    print(out["decisions"], out["findings"])


if __name__ == "__main__":
    main()
