"""Experiment 1 (Chapter 52): the 2025 plan against the 2028 firm.

The 2025 WISP was written from the IRS Publication 5708 template
before any agent existed. The system as built is read from Chapter
44's threat model snapshot (agents, stores, processes, providers)
plus the stores added since (vector index, model cache, consent
ledger, evidence log, gateway log, Pune viewer cache) and the Pune
office. The 2028 plan is the rewrite. Both plans are synthetic; the
system side is the book's own snapshot.
Run: python3 -m chapters.ch52_security_rules.wisp_drift_exp
"""
import json
from collections import Counter
from datetime import date
from pathlib import Path

from levy.compliance.wisp import Plan, System, drift

HERE = Path(__file__).parent
SNAP = HERE.parent / "ch44_threat_model" / "model_snapshot.json"
TODAY = date(2028, 3, 13)
LATER_STORES = {"vector_index", "model_cache", "consent_ledger",
                "evidence_log", "gateway_log", "pune_viewer_cache"}
PROVIDER_NAMES = {"model_api": "model provider"}
BASE_PROVIDERS = {"tax software vendor", "cloud storage",
                  "portal vendor", "managed IT"}


def system():
    comp = json.loads(SNAP.read_text())["model"]["components"]
    agents = {k for k, v in comp.items() if v[0] == "agent"}
    stores = {k for k, v in comp.items() if v[0] == "store"}
    procs = {k for k, v in comp.items() if v[0] == "process"}
    provs = {PROVIDER_NAMES[k] for k, v in comp.items()
             if v[1] == "provider"}
    return System(stores=stores | LATER_STORES | {"pro_software",
                                                  "email"},
                  processes=procs, agents=agents,
                  providers=provs | BASE_PROVIDERS,
                  offices={"office_indianapolis", "office_pune"})


PLAN_2025 = Plan(
    version="2025-1", reviewed=date(2025, 6, 10),
    qualified_individual="Simon Archer",
    inventory={"portal", "documents", "client_file", "pro_software",
               "email", "fax_line", "office_indianapolis"},
    providers=set(BASE_PROVIDERS),
    principals={"staff", "clients"},
    mfa_scope="all staff logins",
    sections={"I", "II", "III", "IV", "V", "VI", "VII"})


def plan_2028(s):
    return Plan(
        version="2028-1", reviewed=date(2028, 2, 25),
        qualified_individual="Simon Archer",
        inventory=s.stores | s.processes | s.offices,
        providers=set(s.providers),
        principals={"staff", "clients"} | s.agents,
        mfa_scope="all individuals; agents by QI-approved "
                  "equivalent (host binding, short grants)",
        sections={"I", "II", "III", "IV", "V", "VI", "VII"})


def main():
    s = system()
    out = {}
    for p in (PLAN_2025, plan_2028(s)):
        d = drift(p, s, TODAY)
        out[p.version] = {"total": len(d),
                          "by_kind": dict(Counter(x.kind for x in d)),
                          "items": [[x.kind, x.item] for x in d]}
        print(p.version, len(d), out[p.version]["by_kind"])
        for x in d:
            print("  ", x.kind, "|", x.item)
    out["system"] = {"stores": sorted(s.stores),
                     "processes": sorted(s.processes),
                     "agents": sorted(s.agents),
                     "providers": sorted(s.providers)}
    (HERE / "wisp_drift_results.json").write_text(
        json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
