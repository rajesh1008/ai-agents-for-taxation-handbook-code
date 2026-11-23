"""Lab 64: the year-end run as a regression test.

Rebuilds the books, runs every control on the fixed books, replays the
fault matrix and checks the numbers the chapter quotes. Any change to the
library that moves one of them fails here first. Writes
lab64_results.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from levy.core.money import D

from . import books2026 as B
from .year_run import check
from .faults_exp import FAULTS, run_fault

HERE = Path(__file__).parent
EXPECT = {"ordinary": D("94122"), "sec179": D("26665"),
          "basis_closing": D("68475.35"), "tax_drafted": D("18528"),
          "tax_corrected": D("18880")}


def main():
    out, led = B.run(verbose=False)
    got = {"ordinary": out["k"]["1 ordinary"],
           "sec179": out["k"]["11 sec 179"],
           "basis_closing": out["basis"].closing,
           "tax_drafted": out["maya_as_drafted"]["tax"],
           "tax_corrected": out["maya_corrected"]["tax"]}
    after = {f.code for f in check()}
    clean = after
    escaped = [f for f in FAULTS if f not in ("F_HEALTH_W2",
                                              "F_STALE_UNFIXED")
               and not ({x.code for x in run_fault(f)} - clean)]
    res = {"tb_ties": out["tb_ties"],
           "numbers_match": {k: got[k] == v for k, v in EXPECT.items()},
           "open_findings_after_fixes": sorted(after),
           "escaped_faults": escaped}
    res["pass"] = (res["tb_ties"] and all(res["numbers_match"].values())
                   and after == {"REV-4020"} and not escaped)
    print(json.dumps(res, indent=1, default=str))
    (HERE / "lab64_results.json").write_text(json.dumps(res, indent=1,
                                                        default=str))
    return res


if __name__ == "__main__":
    main()
