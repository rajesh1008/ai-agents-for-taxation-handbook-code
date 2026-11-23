"""Ashgrove's duty map as of Monday 13 March 2028 (Chapter 51).

Duties are paraphrased from the rules saved in sources/; controls name
the Levy code (paths relative to code/) or the procedure that
discharges them; evidence dates are the story's. The first draft of
the map is DRAFT; the version after the week's work is FINAL.
Run: python3 -m chapters.ch51_circular230.duty_map
"""
import json
from datetime import date
from pathlib import Path

from levy.practice.duties import (Control, Duty, Evidence, check,
                                  coverage)

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
TODAY = date(2028, 3, 13)

D = [
    Duty("C22a", "31 CFR 10.22(a)",
         "Due diligence in preparing returns and in representations"),
    Duty("C22f", "OPR 2026-19 on 10.22",
         "Verify facts produced by AI"),
    Duty("C22c", "OPR 2026-19 on 10.22",
         "Verify citations produced by AI"),
    Duty("C22n", "OPR 2026-19 on 10.22",
         "Verify calculations produced by AI"),
    Duty("C22b", "31 CFR 10.22(b)",
         "Reliance presumption only for persons supervised with care"),
    Duty("C27a", "31 CFR 10.27(a); OPR 2026-19",
         "No billing for time not spent or double billing"),
    Duty("C27d", "OPR 2026-19 on 10.27",
         "Disclose AI activities to clients"),
    Duty("C34a", "31 CFR 10.34(a)",
         "No return positions lacking a reasonable basis"),
    Duty("C34c", "31 CFR 10.34(c)",
         "Inform clients of penalties reasonably likely to apply"),
    Duty("C35", "31 CFR 10.35; OPR 2026-19",
         "Understand the technology, its limits and risks"),
    Duty("C36p", "31 CFR 10.36(a)",
         "Adequate firm procedures for all staff"),
    Duty("C36t", "OPR 2026-19 on 10.36",
         "Train staff on AI risks and requirements"),
    Duty("C36v", "OPR 2026-19 on 10.36",
         "Vet third-party AI tools"),
    Duty("C36m", "OPR 2026-19 on 10.36",
         "Monitor AI accuracy"),
    Duty("C36f", "31 CFR 10.36(b)(2)-(3)",
         "See procedures followed; act promptly on a pattern"),
    Duty("C37a", "31 CFR 10.37(a)(2)(i)-(v)",
         "Written advice on reasonable assumptions and facts"),
    Duty("C37l", "31 CFR 10.37(a)(2)(vi)",
         "Ignore the chance of no audit in written advice"),
    Duty("C37r", "31 CFR 10.37(b)",
         "Rely on others' advice only if reasonable"),
    Duty("T16c", "26 CFR 301.7216-3; Rev. Proc. 2013-14",
         "Valid consent before disclosure or other use"),
    Duty("T16o", "26 CFR 301.7216-2(c)(2), -2(d)",
         "Consent before any disclosure outside the US"),
    Duty("T16s", "26 CFR 301.7216-3(b)(4)",
         "No 1040 SSN abroad without safeguards on both sides"),
    Duty("T16e", "OPR 2026-19; 31 CFR 10.51(a)(15)",
         "Client data only in secure, enterprise-approved AI"),
    Duty("ICAIt", "ICAI Code of Ethics 2026 (technology)",
         "Test and evaluate technology before relying on output"),
    Duty("ICAId", "ICAI Code of Ethics 2026 (confidentiality)",
         "Specific authorisation before training on client data"),
]

C_DRAFT = [
    Control("K-engine", ("C22n", "C22a"), "Engine computes; arithmetic "
            "verifier", "levy/arith/verifier.py", "Owen"),
    Control("K-cite", ("C22c",), "Citation verifier on memos",
            "levy/research/verify.py", "Julia"),
    Control("K-prov", ("C22f", "C22a"), "Provenance seal at review",
            "levy/review/provenance.py", "Julia"),
    Control("K-review", ("C34a", "C22b"), "Credentialed reviewer signs",
            "levy/review/memo.py", "Grace"),
    Control("K-gold", ("C36m", "C35"), "Gold set and release gate",
            "levy/evals/gate.py", "Julia"),
    Control("K-consent", ("T16c",), "Consent validator and ledger",
            "levy/intake/consent.py", "Rebecca"),
    Control("K-gateway", ("T16e", "T16c"), "Gateway checks consent "
            "before a tool call", "levy/tools/gateway.py", "Rohan"),
    Control("K-redact", ("T16s",), "Pune view masks SSNs",
            "levy/tools/redact.py", "Rohan"),
    Control("K-vendor", ("C36v",), "Annual model-provider review",
            None, "Simon"),
    Control("K-train", ("C36t", "C35"), "Annual AI training", None,
            "Rebecca"),
    Control("K-policy", ("C36p",), "Written AI use procedures", None,
            "Grace"),
    Control("K-penalty", ("C34c",), "Penalty paragraph in client "
            "letters", None, "Grace"),
]

E_DRAFT = [
    Evidence("K-engine", "engine test report", date(2028, 3, 10), 30),
    Evidence("K-cite", "memo check log", date(2028, 3, 10), 30),
    Evidence("K-prov", "seal verification log", date(2028, 3, 10), 30),
    Evidence("K-review", "signed review packets", date(2028, 3, 10),
             30),
    Evidence("K-gold", "release gate report", date(2028, 2, 20), 90),
    Evidence("K-consent", "consent ledger export", date(2028, 3, 1),
             30),
    Evidence("K-gateway", "gateway decision log", date(2028, 3, 12),
             7),
    Evidence("K-redact", "Pune view audit", None, 90),
    Evidence("K-vendor", "provider review memo", date(2027, 6, 14),
             365),
    Evidence("K-train", "training attendance", date(2027, 1, 11), 365),
    Evidence("K-policy", "AI procedures v1", date(2027, 7, 1), 365),
    Evidence("K-penalty", "letter template", date(2027, 12, 4), 365),
]

C_FINAL = C_DRAFT + [
    Control("K-fees", ("C27a", "C27d"), "Fee lint on every invoice "
            "run", "levy/practice/fees.py", "Grace"),
    Control("K-flows", ("T16c", "T16o", "T16s"), "Consent audit over "
            "the season's flows", "levy/practice/consent_audit.py",
            "Rebecca"),
    Control("K-pattern", ("C36f",), "Pattern and rubber-stamp report",
            "levy/practice/supervision.py", "Grace"),
    Control("K-shadow", ("T16e", "C36f"), "Shadow-AI egress report",
            "levy/practice/supervision.py", "Simon"),
    Control("K-advice", ("C37a", "C37l", "C37r", "C22b"),
            "Written-advice structure check", "levy/practice/advice.py",
            "Martin"),
    Control("K-pune", ("ICAIt", "ICAId"), "Pune technology sign-off "
            "and no-training clause", None, "Anika"),
]

E_FINAL = [e for e in E_DRAFT if e.control not in
           ("K-redact", "K-train")] + [
    Evidence("K-redact", "Pune view audit", date(2028, 3, 15), 90),
    Evidence("K-train", "training attendance", date(2028, 3, 16), 365),
    Evidence("K-fees", "fee lint report", date(2028, 3, 14), 31),
    Evidence("K-flows", "consent audit report", date(2028, 3, 14), 31),
    Evidence("K-pattern", "supervision report", date(2028, 3, 15), 31),
    Evidence("K-shadow", "egress report", date(2028, 3, 15), 31),
    Evidence("K-advice", "advice check log", date(2028, 3, 16), 31),
    Evidence("K-pune", "Pune sign-off memo", date(2028, 3, 16), 365),
]


def run(controls, evidence, today):
    gaps = check(D, controls, evidence, today, ROOT)
    cov = coverage(D, controls, evidence, today, ROOT)
    return gaps, cov


def main():
    out = {}
    for name, cs, es, day in (("draft", C_DRAFT, E_DRAFT, TODAY),
                              ("final", C_FINAL, E_FINAL,
                               date(2028, 3, 17))):
        gaps, cov = run(cs, es, day)
        tally = {k: sum(1 for v in cov.values() if v == k)
                 for k in ("evidenced", "control only", "none")}
        out[name] = {"gaps": [g.__dict__ for g in gaps],
                     "coverage": cov, "tally": tally,
                     "duties": len(D), "controls": len(cs)}
        print(name, tally)
        for g in gaps:
            print("  ", g.kind, g.ref, g.note)
    (HERE / "duty_map_results.json").write_text(
        json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
