"""Lab 52: the Qualified Individual's annual report and evidence pack.

Reads the results of Experiments 1-3 and the crosswalk, writes the
314.4(i) report to the partners and a manifest of hashed evidence
with population checks. Run the experiments first.
Run: python3 -m chapters.ch52_security_rules.lab52
"""
import json
from pathlib import Path

from levy.compliance.report import Evidence, Report, write_pack

HERE = Path(__file__).parent


def load(name):
    return json.loads((HERE / name).read_text())


def build(grant_export=420):
    c, w = load("controls_results.json"), load("wisp_drift_results.json")
    r, a = load("retention_results.json"), load("access_results.json")
    rep = Report("1 April 2027 to 31 March 2028", "Simon Archer")
    rep.add("Overall status and compliance",
            f"{c['controls']} controls mapped; Safeguards elements "
            f"not covered by a control in place: "
            f"{', '.join(c['uncovered_ftc']) or 'none'}.")
    rep.add("Overall status and compliance",
            f"Consumers whose information we maintain: "
            f"{r['today']['consumers_held']:,}. The small-firm "
            "exceptions in 314.6 do not apply.")
    rep.add("Risk assessment",
            "Threat model reviewed 28 January 2028 (Chapter 44).")
    rep.add("Risk management and control decisions",
            f"WISP rewritten February 2028: 2025 plan showed "
            f"{w['2025-1']['total']} drift items, 2028 plan "
            f"{w['2028-1']['total']}.")
    rep.add("Risk management and control decisions",
            "Agent credentials: host binding and short grants "
            "approved in writing as reasonably equivalent to MFA.")
    rep.add("Service provider arrangements",
            "Model provider under contract; disclosures checked "
            "against consents (Chapters 23 and 51) and masking "
            "(Chapter 45).")
    rep.add("Results of testing",
            f"Access review: {a['exceptions']} exceptions on "
            f"{a['grants']} grants, by kind {a['by_kind']}.")
    rep.add("Results of testing",
            f"Disposal: {r['today']['clients_past_due']:,} former "
            "clients' files past basis and past two years.")
    rep.add("Security events and responses",
            "Events and responses as recorded in the incident "
            "evidence log (Chapter 50).")
    for u in c["uncovered_ftc"]:
        rep.add("Recommendations for changes",
                f"Close element {u}: commission the penetration "
                "test and six-monthly scans.")
    rep.add("Recommendations for changes",
            "Write retention periods for the model cache, vector "
            "index, gateway log, shadow log and Pune viewer cache "
            "before the first records pass two years.")
    items = [
        Evidence("crosswalk", HERE / "controls_results.json"),
        Evidence("wisp drift", HERE / "wisp_drift_results.json"),
        Evidence("retention", HERE / "retention_results.json",
                 r["today"]["records"], r["today"]["records"]),
        Evidence("access review", HERE / "access_results.json",
                 a["grants"], grant_export),
    ]
    return rep, items


def main():
    rep, items = build()
    paths = write_pack(rep, items, HERE / "pack")
    print("missing topics:", rep.missing())
    for e in items:
        print(e.name, e.sha256()[:12], "complete:", e.complete())
    rep2, items2 = build(grant_export=431)
    print("with an 11-row-larger export, complete:",
          items2[3].complete())
    print(paths)


if __name__ == "__main__":
    main()
