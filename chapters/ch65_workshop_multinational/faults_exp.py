"""Experiment 2: seventeen faults across the group's ten controls.

Each fault changes one record in the 2026 decision ledger (group2026.
faulted). A fault is caught by a control that raises a finding it did
not raise on the clean year. Writes faults_results.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import group2026 as G
from .year_run import run_controls

HERE = Path(__file__).parent
FAULTS = {
    "F01": ("GMBH", "Polish sale filed as exempt; VIES had failed"),
    "F02": ("GMBH", "Lyon sale exempt; VIES check not on file"),
    "F03": ("GMBH", "Basel export without export evidence"),
    "F04": ("GMBH", "Paris seminar treated without a person's sign-off"),
    "F05": ("INC", "Illinois sale exempt on an Indiana certificate"),
    "F06": ("INC", "Wisconsin and Pennsylvania nexus left unregistered"),
    "F07": ("IND", "FTS at the treaty rate; Form 41 not filed"),
    "F08": ("INC", "Royalty at 0%; W-8BEN-E expired"),
    "F09": ("IND", "Time-barred GST credit claimed"),
    "F10": ("UKB", "Import VAT claimed above the PVA statement"),
    "F11": ("IND", "Quarter-four true-up not booked; margin 8.2%"),
    "F12": ("INC", "Provision rate reconciliation leaves 50,000"),
    "F13": ("GMBH", "FTS invoice booked by GmbH in euros"),
    "F14": ("INC", "India's Q4 service invoice not booked by Inc"),
    "F15": ("GMBH", "EU invoices sent to a US endpoint, no SCC"),
    "F16": ("IND", "Contractor PAN sent to a cloud model"),
    "F17": ("INC", "Ohio resale exemption; certificate not on file"),
}
NEW = {"intercompany", "gateway_group", "portal"}


def key(f):
    return (f["control"], f["ref"], f["msg"])


def main():
    clean = {key(f) for f in run_controls(*G.faulted(None))}
    rows = []
    for fid, (ent, what) in FAULTS.items():
        new = [f for f in run_controls(*G.faulted(fid))
               if key(f) not in clean]
        by = sorted({f["control"] for f in new})
        rows.append({"fault": fid, "entity": ent, "what": what,
                     "caught_by": by, "findings": [f["msg"] for f in new]})
        print(f"{fid} {ent:5} {by}  {what}")
    controls = sorted({c for r in rows for c in r["caught_by"]})
    res = {"rows": rows, "n": len(rows),
           "caught": sum(bool(r["caught_by"]) for r in rows),
           "single": sum(len(r["caught_by"]) == 1 for r in rows),
           "per_control": {c: sum(c in r["caught_by"] for r in rows)
                           for c in controls},
           "escape_without_new": [r["fault"] for r in rows
                                  if not set(r["caught_by"]) - NEW]}
    print({k: v for k, v in res.items() if k != "rows"})
    (HERE / "faults_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
