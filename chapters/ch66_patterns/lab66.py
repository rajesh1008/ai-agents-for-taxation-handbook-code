"""Lab 66: the catalogue as a regression run.

Passes when (1) every pattern's test exists and every anti-pattern
points at a pattern, (2) the tell scan finds the recorded 117 hits with
no unreviewed hit, and (3) the recorded mutation run shows every named
test failing under its mutation except C04, the known redundancy.
The mutation run itself takes about four minutes; rerun it with
python3 -m chapters.ch66_patterns.mutate_exp before trusting (3) after
any change to a pattern's code. Writes lab66_results.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import audit, catalogue

HERE = Path(__file__).parent


def main():
    problems = catalogue.check()
    summary, totals = audit.main()
    mut = json.loads((HERE / "mutate_results.json").read_text())
    survivors = sorted(r["pattern"] for r in mut["rows"] if not r["caught"])
    res = {"catalogue_problems": problems, "audit_totals": dict(totals),
           "unreviewed": totals.get("unreviewed", 0),
           "mutation_survivors": survivors}
    res["pass"] = (not problems and sum(totals.values()) == 117 + len(audit.ADDED_AFTER)
                   and not res["unreviewed"] and survivors == ["C04"])
    print(json.dumps(res, indent=1))
    (HERE / "lab66_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    main()
