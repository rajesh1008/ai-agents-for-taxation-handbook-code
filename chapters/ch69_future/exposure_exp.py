"""Experiment 1: which of Northbridge's faults would an authority see?

Chapter 65 planted seventeen faults in Northbridge's 2026 group year and
caught all of them with the firm's own controls. This experiment asks
the other side's question: for each fault, when could a tax authority
with the data it holds, or will hold, see it?

  transaction  at the transaction, from data reported in real time
  periodic     at the periodic return, by matching data it already has
  audit        only by examining evidence on audit
  never        outside any tax authority's data (internal, privacy, or
               split between two authorities that do not match)

Each fault is classified twice: under the regimes in force for 2026,
and under the regimes scheduled for July 2030 (ViDA digital reporting
for intra-EU B2B supplies, Directive (EU) 2025/516). The verdicts are
the author's reading, recorded with a reason; they are judgements.
No model calls. Writes exposure_results.json.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
CH65 = HERE.parent / "ch65_workshop_multinational" / "faults_results.json"
CLASSES = ("transaction", "periodic", "audit", "never")

# fault: (2026 class, 2030 class, reason)
VERDICT = {
    "F01": ("periodic", "transaction",
            "Recapitulative statement lists the Polish VAT id; under DRR "
            "the invoice data, id included, is reported per transaction"),
    "F02": ("audit", "audit",
            "The id may be valid; a missing VIES check on file is an "
            "evidence gap no report shows"),
    "F03": ("audit", "audit",
            "Export evidence is a document question; the return shows "
            "only an exempt amount"),
    "F04": ("never", "never",
            "A missing internal sign-off is invisible to any authority"),
    "F05": ("audit", "audit",
            "US sales tax has no transaction reporting; the certificate "
            "is examined on audit"),
    "F06": ("audit", "audit",
            "An unregistered state receives no return to match"),
    "F07": ("transaction", "transaction",
            "The remittance form is filed before payment and shows the "
            "treaty rate claimed"),
    "F08": ("audit", "audit",
            "Form 1042-S shows the exemption claimed; the expired "
            "W-8BEN-E is seen only on examination"),
    "F09": ("periodic", "periodic",
            "The GST system holds invoice dates; a credit claimed after "
            "the time limit can be matched at the return"),
    "F10": ("periodic", "periodic",
            "HMRC issues the PVA statement and can compare it with the "
            "import VAT reclaimed"),
    "F11": ("periodic", "periodic",
            "The margin appears in the transfer-pricing report filed "
            "with the return"),
    "F12": ("never", "never",
            "A provision reconciliation sits in the financial statements; "
            "auditors see it, tax authorities do not"),
    "F13": ("never", "never",
            "A currency mismatch between two group entities' books is "
            "split across two countries"),
    "F14": ("never", "never",
            "India sees the invoice, the US sees no booking; no authority "
            "holds both sides"),
    "F15": ("never", "never",
            "A data-transfer failure is a privacy matter"),
    "F16": ("never", "never",
            "A PAN sent to a cloud model is a privacy matter"),
    "F17": ("audit", "audit",
            "A missing resale certificate is seen only on audit"),
}


def main():
    faults = json.loads(CH65.read_text())["rows"]
    assert {f["fault"] for f in faults} == set(VERDICT)
    rows = []
    for f in faults:
        now, later, why = VERDICT[f["fault"]]
        rows.append({"fault": f["fault"], "entity": f["entity"],
                     "what": f["what"], "firm_caught_by": f["caught_by"],
                     "y2026": now, "y2030": later, "reason": why})
    out = {"rows": rows,
           "y2026": dict(Counter(r["y2026"] for r in rows)),
           "y2030": dict(Counter(r["y2030"] for r in rows)),
           "firm_caught": sum(bool(r["firm_caught_by"]) for r in rows),
           "n": len(rows)}
    for c in CLASSES:
        print(c, out["y2026"].get(c, 0), out["y2030"].get(c, 0))
    print("firm caught", out["firm_caught"], "of", out["n"])
    (HERE / "exposure_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    main()
