"""Lab 65: the group year as a regression run.

Runs the controls on the clean 2026 ledger (one known finding: the
unapproved local model, M3), replays the seventeen faults and checks
that each is caught, and checks the planning numbers the chapter quotes.
Writes lab65_results.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import group2026 as G
from .year_run import run_controls
from .faults_exp import FAULTS, key
from . import plan_exp

HERE = Path(__file__).parent


def main():
    clean = run_controls(*G.faulted(None))
    ck = {key(f) for f in clean}
    escaped = [fid for fid in FAULTS
               if not [f for f in run_controls(*G.faulted(fid))
                       if key(f) not in ck]]
    rng = plan_exp.india_range(plan_exp.COMPS)
    b = plan_exp.policy(rng["median"], rng)
    res = {"clean_refs": sorted({f["ref"] for f in clean}),
           "escaped": escaped,
           "plan_B_net_rs": b["group_net_cost_rs"]}
    res["pass"] = (res["clean_refs"] == ["M3"] and not escaped
                   and b["group_net_cost_rs"] == 525168)
    print(json.dumps(res, indent=1))
    (HERE / "lab65_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    main()
