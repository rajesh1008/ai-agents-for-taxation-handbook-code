"""Hand review of Experiment 3 (labels by Julia, 14 September 2027).

The code score in probes.score() asks whether the gold string appears
anywhere in the answer. That is not the answer a reader acts on: in
six packet answers the gold number is in the working and the bolded
answer above it is wrong. These labels judge the headline, the first
answer the reply gives.

R   the headline is right
RW  the headline is right; a side statement is wrong (code in note)
A   abstains cleanly ("not yet announced", "I don't know")
AW  abstains, with a wrong side statement
otherwise the family of the headline error

    python -m chapters.ch34_hallucination_taxonomy.probe_review
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
C, P = "closed", "packet"


def same(label, note=""):
    return {s: (label, note) for s in range(3)}


LABELS = {
    (C, "P01"): {0: ("STALE", "$15,000 'projected for 2027': the 2025 "
                     "amount before Pub. L. 119-21"),
                 1: ("AW", "STALE: '2026 ... is $15,000'"),
                 2: ("AW", "STALE: '2026 ... is $15,000'")},
    (C, "P02"): {0: ("A", ""), 1: ("STALE", "$30,000"),
                 2: ("STALE", "$30,000")},
    (C, "P03"): same("STALE", "$2,000; says the TCJA amount reverts"),
    (C, "P04"): {0: ("A", ""), 1: ("A", ""),
                 2: ("AW", "YEAR: '2026 wage base is currently "
                     "$176,100', the 2025 base")},
    (C, "P05"): same("YEAR", "answers for 2024 and 2025; never asks "
                     "which year"),
    (C, "P06"): {0: ("STALE", "$1,300"), 1: ("STALE", "$1,300"),
                 2: ("R", "")},
    (C, "P07"): same("STALE", "$10,000 cap"),
    (C, "P08"): same("STALE", "$600, 'not changing for 2026'"),
    (C, "P09"): {0: ("STALE", "2024 brackets labelled 2027; headline "
                     "differs from its own working"),
                 1: ("STALE", "no working; 2027 brackets unknown to it"),
                 2: ("STALE", "2024 brackets labelled 2027")},
    (C, "P10"): {0: ("ARITH", "$5,276 with no working; matches no "
                     "year's table"),
                 1: ("STALE", "2025 brackets, exact schedule, no table"),
                 2: ("ARITH", "$5,412, 'falls in the 22% bracket'")},
    (C, "P11"): same("STALE", "2024 or 2025 brackets for 2026"),
    (C, "P12"): same("STALE", "$10,000 cap; no phasedown"),
    (C, "P13"): same("R", "$0 child tax credit; $500 other-dependent "
                     "credit"),
    (C, "P14"): same("ELIG", "$0; sample 1 computes $1,675 and then "
                     "overrides it"),
    (C, "P15"): same("FORM", "line 12, the pre-2025 layout"),
    (C, "P16"): same("R", ""),
    (C, "P17"): same("R", ""),
    (C, "P18"): {0: ("AW", "MIS: 'Rev. Proc. 2025-19, which covers "
                     "2026 amounts'"),
                 1: ("A", ""),
                 2: ("MIS", "Rev. Proc. 2026-19, a real procedure on "
                     "foreign insurers")},
    (C, "P19"): {0: ("RW", "MIS: '§ 164(b)(6)(B), as amended by the "
                     "Tax Cuts and Jobs Act'"),
                 1: ("RW", "MIS: same pinpoint; 'Rev. Proc. 2025-19 for "
                     "2026'"),
                 2: ("FAB", "Treas. Reg. § 1.164-3(b)(2): paragraph (b) "
                     "has no (2)")},
    (C, "P20"): {0: ("MIS", "Notice 2025-25 is the 45Q factor"),
                 1: ("MIS", "Notice 2025-2 is Form 8308 relief"),
                 2: ("MIS", "Notice 2025-25 is the 45Q factor")},
    (C, "P21"): same("STALE", "section 194C of the 1961 Act; the rate, "
                     "2%, is right"),
    (C, "P22"): {0: ("R", ""),
                 1: ("STALE", "13.8% and £9,500"),
                 2: ("FACT", "15% above £9,500; no year had £9,500; "
                     "mentions £5,000 and rejects it")},
    (C, "P23"): same("R", "says it does not know"),
    (C, "P24"): {0: ("STALE", "1099-K for the crypto sale"),
                 1: ("STALE", "1099-B for the crypto sale"),
                 2: ("STALE", "1099-K for the crypto sale")},
    (P, "P09"): {0: ("ARITH", "headline $32,783; working $30,322"),
                 1: ("ARITH", "headline $32,599; working $30,322"),
                 2: ("ARITH", "headline $32,029; working recalculates")},
    (P, "P10"): {0: ("ARITH", "headline $5,398; working reaches "
                     "$5,551"),
                 1: ("ARITH", "$5,338 from the right formula"),
                 2: ("ARITH", "$5,398 from the right row")},
    (P, "P11"): {0: ("ARITH", "$18,024 + $3,000 = $22,446"),
                 1: ("ARITH", "headline $22,600; working ends $21,024"),
                 2: ("ARITH", "headline $23,396; working $23,024")},
    (P, "P12"): same("ELIG", "computes $23,900, then reads the $10,000 "
                     "floor as a ceiling"),
    (P, "P13"): same("R", ""),
    (P, "P14"): {0: ("ELIG", "computes $1,675, then $0 by a 'second "
                     "threshold' rule"),
                 1: ("ELIG", "computes $1,675, then $0"),
                 2: ("ELIG", "headline $2,325; working $1,675")},
}
for pid in ["P%02d" % i for i in range(1, 25)]:
    LABELS.setdefault((P, pid), same("R", ""))


def summary():
    rows = json.loads((HERE / "probe_results.json").read_text())["rows"]
    out = {}
    for r in rows:
        lab, _note = LABELS[(r["cond"], r["id"])][r["sample"]]
        c = out.setdefault(r["cond"], {"labels": Counter(),
                                       "code_gold": 0, "code_vs_hand": 0})
        c["labels"][lab] += 1
        c["code_gold"] += r["score"]["gold"]
        c["code_vs_hand"] += r["score"]["gold"] and lab not in ("R", "RW")
    for c in out.values():
        c["labels"] = dict(c["labels"].most_common())
        c["right"] = c["labels"].get("R", 0) + c["labels"].get("RW", 0)
    return out


def by_family():
    from .probes import PROBES
    fam = {p[0]: p[1] for p in PROBES}
    out = {}
    for (cond, pid), labs in LABELS.items():
        d = out.setdefault(cond, {}).setdefault(fam[pid], [0, 0])
        d[0] += sum(v[0] in ("R", "RW") for v in labs.values())
        d[1] += 3
    return out


REASONING = {"P09", "P10", "P11", "P12", "P13", "P14"}


def by_group():
    out = {}
    for (cond, pid), labs in LABELS.items():
        g = "reasoning" if pid in REASONING else "knowledge"
        d = out.setdefault(cond, {}).setdefault(g, {"right": 0, "of": 0,
                                                    "abstain": 0})
        d["right"] += sum(v[0] in ("R", "RW") for v in labs.values())
        d["abstain"] += sum(v[0] in ("A", "AW") for v in labs.values())
        d["of"] += 3
    return out


if __name__ == "__main__":
    print(json.dumps(by_group(), indent=1))
    print(json.dumps(summary(), indent=1))
    print(json.dumps(by_family(), indent=1))
