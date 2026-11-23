"""Ashgrove's control crosswalk, March 2028 (Chapter 52).

Each control names its code path (relative to code/) or is a
procedure (""), and the elements and criteria it supports. The
mapping is the firm's judgement for its auditor to test.
Run: python3 -m chapters.ch52_security_rules.controls
"""
import json
from pathlib import Path

from levy.compliance.crosswalk import (Control, matrix,
                                       objectives_uncovered, reuse,
                                       uncovered)
from levy.compliance.safeguards import ELEMENTS, applicable

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
C = Control
CONTROLS = [
    C("K01", "Qualified Individual named in writing", "", ("a",),
      ("CC1.3",), ("5.2",), ("A.3",)),
    C("K02", "Threat model and written risk assessment",
      "levy/security/threatmodel.py", ("b1", "b2"),
      ("CC3.1", "CC3.2"), (), ("A.5",)),
    C("K03", "Agent identities and short grants",
      "levy/security/identity.py", ("c1", "c8"),
      ("CC6.1", "CC6.2", "CC6.3"), ("5.15", "5.18", "8.5"), ("A.9",)),
    C("K04", "Gateway policy and decision log", "levy/tools/gateway.py",
      ("c1", "c8", "d1"), ("CC6.1", "CC7.2"), ("8.15", "8.16"),
      ("A.6",)),
    C("K05", "Vault and tokens before the model",
      "levy/security/vault.py", ("c3",), ("CC6.1", "CC6.7"),
      ("8.11", "8.24"), ("A.7",)),
    C("K06", "Inventory and plan drift check", "levy/compliance/wisp.py",
      ("c2",), ("CC3.2",), ("5.9",), ("A.4",)),
    C("K07", "Supply-chain vetting of servers and skills",
      "levy/security/skill_vet.py", ("c4",), ("CC8.1",),
      ("8.25", "8.29"), ("A.6",)),
    C("K08", "MFA for every staff login", "", ("c5",), ("CC6.1",),
      ("8.5",)),
    C("K09", "Agent credentials: host binding, QI-approved equivalent",
      "levy/security/identity.py", ("c5",), ("CC6.1",), ("8.5",),
      ("A.9",)),
    C("K10", "Retention and disposal check",
      "levy/compliance/retention.py", ("c6",), ("C1.2", "CC6.5"),
      ("5.33", "8.10"), ("A.7",)),
    C("K11", "Release gate and change control", "levy/evals/gate.py",
      ("c7", "g"), ("CC8.1",), ("8.32",), ("A.6",)),
    C("K12", "Detection signals and pages", "levy/incident/signals.py",
      ("c8", "d1"), ("CC7.2", "CC7.3"), ("8.16",)),
    C("K13", "Vulnerability scans six-monthly and annual pen test", "",
      ("d2",), ("CC7.1",), ("8.8",), (), "planned"),
    C("K14", "Training with signed acknowledgments", "", ("e",),
      ("CC1.4", "CC2.2"), ("6.3",), ("A.4",)),
    C("K15", "Service-provider review incl. model provider", "",
      ("f",), ("CC9.2",), ("5.19", "5.20", "5.22", "5.23"),
      ("A.10",)),
    C("K16", "Runbook and notification clocks",
      "levy/incident/runbook.py", ("h", "j"), ("CC7.4", "CC7.5"),
      ("5.24", "5.26"), ()),
    C("K17", "Hash-chained evidence log", "levy/incident/evidence.py",
      ("h",), ("CC7.4",), ("5.28",), ()),
    C("K18", "Qualified Individual's annual report", "", ("i",),
      ("CC2.2", "CC4.2"), ("5.35",), ()),
    C("K19", "Hidden-text and injection checks",
      "levy/security/hidden_text.py", ("d1",), ("CC7.1",), ("8.29",),
      ("A.6",)),
    C("K20", "Consent audit at the moment of disclosure",
      "levy/practice/consent_audit.py", (), ("C1.1",), ("5.34",),
      ("A.7",)),
    C("K21", "AI procedures and duty map", "levy/practice/duties.py",
      (), ("CC5.3",), ("5.1",), ("A.2", "A.3")),
]
OBJECTIVES = [f"A.{i}" for i in range(2, 11)]


def main():
    missing_code = [c.id for c in CONTROLS
                    if c.path and not (ROOT / c.path).exists()]
    held = 9865
    rp = HERE / "retention_results.json"
    if rp.exists():
        held = json.loads(rp.read_text())["today"]["consumers_held"]
    claimed = applicable(4950)
    req = applicable(held)
    out = {
        "controls": len(CONTROLS),
        "procedures": sum(1 for c in CONTROLS if not c.path),
        "missing_code": missing_code,
        "uncovered_ftc": uncovered(CONTROLS, req),
        "claimed_count": 4950,
        "consumers_held": held,
        "uncovered_if_claimed": uncovered(CONTROLS, claimed),
        "uncovered_42001": objectives_uncovered(CONTROLS, OBJECTIVES),
        "required_elements": len(req),
        "small_firm_elements": len(claimed),
        "matrix": matrix(CONTROLS),
        "reuse": dict(reuse(CONTROLS)),
        "no_ftc": [c.id for c in CONTROLS if not c.ftc],
    }
    multi = sum(1 for v in out["reuse"].values() if v >= 3)
    out["serve_3_or_more"] = multi
    print({k: v for k, v in out.items() if k != "matrix"})
    (HERE / "controls_results.json").write_text(
        json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
