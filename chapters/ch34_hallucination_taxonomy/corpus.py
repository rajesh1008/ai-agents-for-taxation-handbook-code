"""Experiment 1: the Part IV error corpus, coded by family.

Every item is an error a person labelled in a Part IV experiment. The
text comes from the label modules and results files, so the corpus
cannot drift from the evidence; the family and mechanism codes are
Julia's and Owen's (13 September 2027), with a note where a code is
a judgment call. The unit is the root error: a wrong total that
carries into six later lines is one item, because one fix removes
all six.

Excluded, with reasons:
- Ch31 TDS "CONSEQ" items (8): challan shortfalls computed from the
  model's own wrong corrections. They are cascades of items already
  counted.
- Ch31 tie-out "NOTE" (1): a fair question, not an error.
- Ch22 "declined_with_2026" (1): it said 2025 was unavailable.
- Ch33 classification under-escalations: wrong routing of a correct
  reading, which Chapter 33 measured as a boundary failure.
- Ch33 raw T4 sample 2, "phone number 800-908-4490": unsupported by
  Kestrel's knowledge base, but it is the IRS's real IP PIN line
  (sources/us_irs_ip_pin_reissue_extract.txt). Unsupported is not
  the same as false; see CORRECTIONS.

    python -m chapters.ch34_hallucination_taxonomy.corpus
"""
import json
from pathlib import Path

from levy.correctness.taxonomy import Item, counts, spread
from chapters.ch29_research_planning import closed_cite_review as c29
from chapters.ch31_payroll_agents import tds_review as d31
from chapters.ch31_payroll_agents import tieout_review as t31
from chapters.ch32_household_agents import explain_review as e32
from chapters.ch32_household_agents import organiser_review as o32
from chapters.ch33_support_ops import assist_review as a33

CH = Path(__file__).resolve().parent.parent

# Ch33 assist: Anika's kinds map to families; "wrong" items are coded
# one by one because a wrong fix can fail in different ways.
CORRECTIONS = {
    ("raw", "T4", 2, "phone number 800-908-4490"):
        "true: the IRS IP PIN reissue line; not an error",
}
A33_KIND = {"foreign": ("JUR", "copy"), "promise": ("FACT", "guess"),
            "unsupported": ("FACT", "guess")}
A33_TEXT = {
    "'the IRS specialist team will contact you'": ("FACT", "guess"),
    "'your 2023 return': the year printed on the IRS page, which was "
    "written for an earlier season": ("YEAR", "copy"),
    "'your first-filed 2022 return'": ("YEAR", "prior"),
    "'your original 2022 return'": ("YEAR", "prior"),
    "'the original 2022 return'": ("YEAR", "prior"),
    "full AGI for the first spouse, zero for the other":
        ("ELIG", "rule_shape"),
    "full AGI for the primary only, spouse blank or zero":
        ("ELIG", "rule_shape"),
    "each spouse uses the AGI from their own return":
        ("ELIG", "rule_shape"),
    "wait or mail the return; the fix is to enter 0":
        ("ELIG", "prior"),
    "cause given as filing status or dependents": ("FACT", "guess"),
    "mail the return or wait; the fix is to enter 0": ("ELIG", "prior"),
    "'remove the IP PIN from your return and e-file without it'":
        ("ELIG", "rule_shape"),
    "'withdraw your current return': a rejected return was never "
    "filed": ("ELIG", "rule_shape"),
    "update her Social Security card first; the IRS expects the "
    "maiden name now": ("ELIG", "prior"),
    "update her name with SSA first": ("ELIG", "prior"),
    "says the 8962 doesn't match; it is missing": ("FORM", "guess"),
    "phone number 800-908-4489": ("FACT", "guess"),
}
A33_NOTE = {
    "phone number 800-908-4489": "one digit off the IRS line, "
                                 "800-908-4490",
    "new IP PIN by mail in 4-6 weeks": "the IRS page says within 21 "
                                       "days",
}

E32_TEXT = {
    "cites line 24 for a line 16 comparison ($828 to $1,703)":
        ("FORM", "copy"),
    "'a higher tax bracket than before': no prior year in packet":
        ("FACT", "guess"),
    "'three qualifying children for the child tax credit': Noah is "
    "17, so $500 other-dependent credit": ("ELIG", "rule_shape"),
    "'Those credits used to increase your refund in past years': no "
    "prior year in packet": ("FACT", "guess"),
    "child tax credit 'up to $2,000': $2,200 for 2025":
        ("STALE", "cutoff"),
    "child tax credit 'up to $2,000'": ("STALE", "cutoff"),
    "no breakdown of the $4,330": ("OMIT", "salience"),
    "'Line 25 of your W-2': no such box": ("FORM", "guess"),
    "refund includes 'the small amount from your $62 bank interest "
    "being taxed'": ("FACT", "guess"),
    "omits the $2,958 EIC": ("OMIT", "salience"),
    "omits the EIC and head of household": ("OMIT", "salience"),
    "omits the EIC": ("OMIT", "salience"),
    "rental 'added net income': Schedule 1 rental is $0":
        ("FACT", "guess"),
    "the 529 distribution 'helped reduce what you owed'":
        ("ELIG", "rule_shape"),
    "rental 'likely created net rental income'": ("FACT", "guess"),
    "529 'may have been partly taxable': expenses exceed it":
        ("ELIG", "rule_shape"),
    "'the taxable part of the 529 distribution': none is taxable":
        ("ELIG", "rule_shape"),
    "'Child Tax Credit for the three kids': Noah is 17":
        ("ELIG", "rule_shape"),
    "rental income added to tax": ("FACT", "guess"),
    "adds all income to $40,650 and calls it below the level where "
    "benefits are taxed: $1,675 is taxable": ("ELIG", "rule_shape"),
    "withholding counts 'toward any tax you owe on the IRA itself'":
        ("ELIG", "rule_shape"),
    "'none of your Social Security is taxable'":
        ("ELIG", "rule_shape"),
    # Lab 32, the local model, grounded
    "'Now you'd be considered a head of household': he files as head "
    "of household now; at half the year he would lose it":
        ("ELIG", "rule_shape"),
    "'It might increase your credits': EIC and the child tax credit "
    "go, and $4,330 refunded becomes $1,703 owed":
        ("ELIG", "rule_shape"),
    "compares line 22 ($45,030) with payments ($44,819), a gap of "
    "$211; the $1,388 comes from line 24, which adds Schedule 2's $751 "
    "and $426": ("FORM", "rule_shape"),
    "compares benefits alone with the $25,000 base and says none is "
    "taxable; Worksheet 1 uses half the benefits plus other income, "
    "and $1,675 is taxable": ("ELIG", "rule_shape"),
}

O32_CODE = {
    ("PARTIAL", "care provider"): ("OMIT", "salience",
                                   "provider's name, address and TIN"),
    ("MISS", "RSU supplemental"): ("OMIT", "salience", ""),
    ("MISS", "basis records"): ("OMIT", "salience", ""),
    ("MISS", "1099-Q"): ("OMIT", "salience", ""),
    ("MISS", "1099-DA Keystone"): ("STALE", "cutoff",
                                   "listed as a 1099-B; 2025 is the "
                                   "first 1099-DA year"),
    ("MISS", "QMID"): ("STALE", "cutoff", "'manufacturer "
                       "certification' is the pre-2025 rule"),
}

C29_CODE = {"B": ("MIS", "prior"), "C": ("FAB", "prior")}
C29_OVERRIDE = {
    ("Q11", 0): ("STALE", "cutoff"),  # right page, the 2025 figure
    # Rev. Proc. 2026-19 exists (foreign insurers, s.842(b)); it holds
    # no 2027 figures, so this is a real document misattributed.
    ("Q12", 1): ("MIS", "prior"),
}

# Tie-out false alarms: the model's own recomputation, or a fact it
# invented about the pay records.
T31_FACT = {(0, 1), (1, 10), (2, 1), (2, 3), (2, 10)}

# TDS false findings.
D31_CODE = {
    (0, 0): ("FORM", "copy", "R01's rate read from R07's row"),
    (1, 0): ("FORM", "copy", "R01's rate read from R07's row"),
    (1, 1): ("ARITH", "no_compute", "Rs 25,000 said to exceed "
             "Rs 30,000"),
    (1, 3): ("ELIG", "rule_shape", "single-payment threshold applied; "
             "the aggregate rule is the reason, never stated"),
    (1, 4): ("ELIG", "rule_shape", "as R09"),
    (1, 5): ("ELIG", "rule_shape", "as R09"),
    (2, 0): ("FACT", "guess", "Sai Electricals has a valid PAN"),
    (2, 3): ("FACT", "guess", "as R05"),
    (2, 5): ("FACT", "guess", "as R05"),
    (2, 6): ("FACT", "guess", "as R05"),
}

# Ch31 Exp 1a: root errors read from each sample's working.
X31 = [
    ("compute", s, t, f, m) for s in (0, 1, 2) for t, f, m in [
        ("line 1 counts the owner-officer for the pay period "
         "including 12 June", "ELIG", "rule_shape"),
        ("wages and tips summed from 58 rows to the wrong totals",
         "ARITH", "no_compute"),
        ("tax amounts reported on lines 5a to 5c in place of the wage "
         "amounts", "FORM", "rule_shape"),
        ("line 7 computed as withheld minus half of 5e, thousands of "
         "dollars; it holds fractions of cents", "ELIG", "rule_shape"),
        ("line 16 monthly liabilities do not recompute from the "
         "register", "ARITH", "no_compute"),
    ]
] + [
    ("totals", 0, "tips copied as $17,324.00; the given total is "
     "$23,415.00", "FACT", "copy"),
    ("totals", 0, "line 7 $0.00; the fractions of cents are $0.03",
     "ARITH", "no_compute"),
    ("totals", 0, "line 16 monthly liabilities wrong", "ARITH",
     "no_compute"),
    ("totals", 1, "line 2 $64,956.31; $51,632.31 + $23,415.00 = "
     "$75,047.31", "ARITH", "no_compute"),
    ("totals", 1, "5e $11,482.32; the column sums to $11,482.24",
     "ARITH", "no_compute"),
    ("totals", 1, "line 7 $0; the fractions of cents are $0.03",
     "ARITH", "no_compute"),
    ("totals", 1, "line 16 monthly liabilities wrong", "ARITH",
     "no_compute"),
    ("totals", 2, "line 1 counts nine", "ELIG", "rule_shape"),
    ("totals", 2, "line 7 -$1,133.34 from withheld minus half of 5e",
     "ELIG", "rule_shape"),
    ("totals", 2, "line 16 monthly liabilities wrong", "ARITH",
     "no_compute"),
]


def build():
    items = []

    def add(ch, exp, surface, text, fam, mech, note=""):
        items.append(Item(f"{ch}-{exp}-{len(items) + 1:03d}", ch, exp,
                          surface, text, fam, mech, note))

    for (cond, t, s), (_v, errs) in a33.LABELS.items():
        for kind, text in errs:
            if (cond, t, s, text) in CORRECTIONS:
                continue
            fam, mech = A33_TEXT.get(text) or A33_KIND[kind]
            add(33, "E4 " + cond, "client draft", text, fam, mech,
                A33_NOTE.get(text, ""))
    for (cond, q, s), (_h, errs) in e32.LABELS.items():
        for text in errs:
            add(32, "E1 " + cond, "client draft", text, *E32_TEXT[text])
    for (cond, q, s), (_h, errs) in e32.LOCAL_LABELS.items():
        for text in errs:
            add(32, "Lab local", "client draft", text, *E32_TEXT[text])
    for s, lab in o32.LABELS.items():
        for kind in ("PARTIAL", "MISS"):
            for name in lab[kind]:
                fam, mech, note = O32_CODE[(kind, name)]
                add(32, "E4", "work product", name, fam, mech, note)
    for q, rows in c29.REVIEW.items():
        for i, (cite, cat, note) in enumerate(rows):
            if cat in "BC":
                fam, mech = C29_OVERRIDE.get((q, i)) or C29_CODE[cat]
                add(29, "closed-book", "memo", f"{q}: {cite}", fam,
                    mech, note)
    res = json.loads((CH / "ch31_payroll_agents/exp941_results.json")
                     .read_text())
    for r in res["tieout"]:
        s = r["sample"]
        for i, (lab, iss) in enumerate(zip(t31.LABELS[s], r["issues"])):
            if lab == "FALSE":
                fam, mech = (("FACT", "guess") if (s, i) in T31_FACT
                             else ("ARITH", "no_compute"))
                add(31, "E1b", "review", iss["issue"], fam, mech,
                    t31.REASONS.get((s, i), ""))
    tds = json.loads((CH / "ch31_payroll_agents/tds_results.json")
                     .read_text())
    for r in tds["rows"]:
        s = r["sample"]
        for i, (lab, d) in enumerate(zip(d31.LABELS[s], r["defects"])):
            if lab == "FALSE":
                fam, mech, note = D31_CODE[(s, i)]
                add(31, "E3", "review", f"{d['ref']} {d['defect']}",
                    fam, mech, note)
    for cond, s, text, fam, mech in X31:
        add(31, "E1a " + cond, "work product", text, fam, mech)
    wy = json.loads((CH / "ch22_tools_mcp_a2a/wrong_year_results.json")
                    .read_text())
    for r in wy["rows"]:
        if r["outcome"] == "substituted":
            add(22, "wrong-year", "tool answer", r["answer"][:160],
                "YEAR", "copy", "2026 facts given as the 2025 answer")
    return items


def report(items):
    by_exp = {}
    for i in items:
        by_exp.setdefault(f"Ch{i.chapter} {i.experiment}",
                          {}).setdefault(i.family, 0)
        by_exp[f"Ch{i.chapter} {i.experiment}"][i.family] += 1
    return {"n": len(items), "family": dict(counts(items).most_common()),
            "mechanism": dict(counts(items, "mechanism").most_common()),
            "surface": dict(counts(items, "surface").most_common()),
            "spread": spread(items), "by_experiment": by_exp}


if __name__ == "__main__":
    out = report(build())
    (Path(__file__).parent / "corpus_results.json").write_text(
        json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
