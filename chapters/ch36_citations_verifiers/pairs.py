"""Claim-source pairs for the entailment test (Chapter 36).

REAL: the fifteen Chapter 29 closed-book citations that resolve to held
text, paired with the answer's reason sentence. Labelled by hand on 16
Nov 2026 IST: "yes" means every point the sentence attributes to that
citation is in the text. Chapter 29's A/B label was about the pinpoint;
this label is about the sentence, so Q07's right pinpoint with a
miscounted sixty months is "no".

BUILT: for each research question, one claim written from the gold
answer, paired with its supporting text (yes), with a neighbouring
paragraph of the same instrument (no: not addressed), and a changed
claim with the supporting text (no: contradicted).
"""
import json
from pathlib import Path

from levy.verify.registry import paragraphs
from levy.verify.resolver import resolve
from chapters.ch29_research_planning.closed_cite_review import REVIEW

CH = Path(__file__).resolve().parent.parent
REAL_LABELS = {
    ("Q01", "Treas. Reg. § 301.7701-3(c)(1)(i)"): ("no", "says Form 8832 is how to elect; nothing on needing it before Form 2553"),
    ("Q01", "Treas. Reg. § 301.7701-3(g)(1)(iv)"): ("no", "deemed contribution; nothing on Form 8832"),
    ("Q02", "IRC § 1362(b)(1)(B)"): ("yes", "15th day of the 3d month; March 15 for a calendar year"),
    ("Q03", "IRC § 1362(b)(1)(B)"): ("no", "the next-year rule is (b)(3)"),
    ("Q04", "Rev. Proc. 2013-30, § 4.01(3)"): ("no", "defines Effective Date only"),
    ("Q05", "Rev. Proc. 2013-30, § 4.01(3)"): ("no", "the intent requirement is 4.02(1)"),
    ("Q06", "IRC § 1362(b)(1)(B)"): ("yes", "the sentence attributes the 2-months-and-15-days rule to it"),
    ("Q06", "Treas. Reg. § 301.7701-3(c)(1)(iv)"): ("no", "sixty-month limit; the 75 days is (c)(1)(iii)"),
    ("Q07", "Treas. Reg. § 301.7701-3(c)(1)(iv)"): ("no", "right pinpoint; sixty months from 1 May 2027 runs past 2029, so the sentence is contradicted"),
    ("Q07", "Treas. Reg. § 301.7701-3(g)(1)(iii)"): ("no", "deemed liquidation; nothing on the sixty months"),
    ("Q08", "Treas. Reg. § 301.7701-3(g)(1)(iv)"): ("yes", ""),
    ("Q08", "Treas. Reg. § 301.7701-3(g)(3)"): ("no", "timing of deemed transactions; not the contribution"),
    ("Q10", "Circular 230, §10.37(a)(2)(ii)"): ("no", "the audit rule is (a)(2)(vi)"),
    ("Q11", "Social Security Administration, Contribution and Benefit Base, https://www.ssa.gov/oact/cola/cbb.html"): ("no", "text says $192,300; the sentence says $176,100"),
    ("Q14", "Rev. Proc. 2013-30, § 4.03(2)"): ("no", "filing with the Service Center; the 60 days is in the Form 2553 instructions"),
}

# qid: (claim, support cite or pid, neighbour cite or pid, changed claim)
BUILT = {
    "Q01": ("An LLC electing S corporation status by filing Form 2553 is not required to file Form 8832 as well.",
            "PUB3402-2553", "Treas. Reg. § 301.7701-3(c)(1)(i)",
            "An LLC electing S corporation status must file Form 8832 before it files Form 2553."),
    "Q02": ("Form 2553 is timely for the tax year it is to take effect if filed no more than 2 months and 15 days after the beginning of that tax year.",
            "I2553-WHEN", "I2553-ACCEPT",
            "Form 2553 is timely for the tax year it is to take effect if filed no more than 4 months and 15 days after the beginning of that tax year."),
    "Q03": ("An S election made after the 15th day of the 3rd month of the taxable year is treated as made for the following taxable year.",
            "IRC § 1362(b)(3)", "IRC § 1362(b)(1)(B)",
            "An S election made after the 15th day of the 3rd month of the taxable year is still treated as made for that same taxable year."),
    "Q04": ("Relief under Rev. Proc. 2013-30 must be requested within 3 years and 75 days after the Effective Date.",
            "RP-2013-30-4.02", "Rev. Proc. 2013-30, § 4.01(3)",
            "Relief under Rev. Proc. 2013-30 must be requested within 2 years and 75 days after the Effective Date."),
    "Q05": ("To obtain relief, the requesting entity must have intended to be classified as an S corporation as of the Effective Date.",
            "RP-2013-30-4.02", "Rev. Proc. 2013-30, § 4.03(1)",
            "To obtain relief, the requesting entity does not need to show that it intended to be an S corporation as of the Effective Date."),
    "Q06": ("The effective date specified on Form 8832 cannot be more than 75 days before the date on which the election is filed.",
            "Treas. Reg. § 301.7701-3(c)(1)(iii)", "Treas. Reg. § 301.7701-3(c)(1)(iv)",
            "The effective date specified on Form 8832 can be up to 120 days before the date on which the election is filed."),
    "Q07": ("After an elective change in classification, the entity cannot change its classification by election again during the sixty months after the effective date, unless the Commissioner permits it.",
            "Treas. Reg. § 301.7701-3(c)(1)(iv)", "Treas. Reg. § 301.7701-3(g)(1)(iii)",
            "After an elective change in classification, the entity cannot change its classification by election again during the twelve months after the effective date."),
    "Q08": ("When a disregarded entity elects to be an association, the owner is deemed to contribute all of the entity's assets and liabilities to the association in exchange for its stock.",
            "Treas. Reg. § 301.7701-3(g)(1)(iv)", "Treas. Reg. § 301.7701-3(g)(1)(iii)",
            "When a disregarded entity elects to be an association, the owner is deemed to sell all of the entity's assets to the association for cash."),
    "Q09": ("The deemed transfer on the election can produce taxable gain if the LLC's liabilities exceed the basis of its assets.",
            "TA-2020-DEEMED", "TA-2020-TIMING",
            "The deemed transfer on the election is tax-free even when the LLC's liabilities exceed the basis of its assets."),
    "Q10": ("In evaluating a Federal tax matter in written advice, a practitioner must not take into account the possibility that a return will not be audited.",
            "Circular 230, § 10.37(a)(2)(vi)", "Circular 230, § 10.37(a)(2)(ii)",
            "In evaluating a Federal tax matter in written advice, a practitioner may take into account that a return is unlikely to be audited."),
    "Q11": ("For earnings in 2027, the OASDI contribution and benefit base is $192,300.",
            "SSA-2027-BASE", "IRS-REASCOMP",
            "For earnings in 2027, the OASDI contribution and benefit base is $176,100."),
    "Q12": ("For 2027, the section 199A threshold amount for married individuals filing joint returns is $416,600.",
            "Rev. Proc. 2026-35, § 3.28", "Rev. Proc. 2026-35, § 3.15",
            "For 2027, the section 199A threshold amount for married individuals filing joint returns is $566,600."),
    "Q13": ("Health insurance premiums an S corporation pays for a more-than-2-percent shareholder-employee are reportable as wages on that shareholder's Form W-2.",
            "IRS-2PCT-HEALTH", "IRS-REASCOMP",
            "Health insurance premiums an S corporation pays for a more-than-2-percent shareholder-employee are excluded from that shareholder's Form W-2 wages."),
    "Q14": ("A corporation should generally receive a determination on its S election within 60 days after filing Form 2553.",
            "I2553-ACCEPT", "Rev. Proc. 2013-30, § 4.03(2)",
            "A corporation should generally receive a determination on its S election within 10 days after filing Form 2553."),
}
INFERENCE = {"Q09"}   # supported only by implication (tax-free *if* ...)


def text_of(ref: str) -> str:
    P = paragraphs()
    if ref in P:
        return P[ref].text
    r = resolve(ref)
    assert r.ok, (ref, r.status)
    return r.text


def real():
    res = json.loads((CH / "ch29_research_planning" / "research_results.json"
                      ).read_text())
    rows = {r["id"]: r for r in res["rows"]}
    out = []
    for q, items in REVIEW.items():
        for cite, cat, _n in items:
            r = resolve(cite)
            if not r.ok:
                continue
            gold, note = REAL_LABELS[(q, cite)]
            out.append({"id": f"R-{q}-{len(out)}", "q": q, "kind": "real",
                        "claim": rows[q]["closed"]["reason"], "cite": cite,
                        "source": r.text, "gold": gold, "note": note,
                        "ch29": cat})
    return out


def built():
    out = []
    for q, (claim, sup, nb, changed) in BUILT.items():
        out.append({"id": f"B-{q}-S", "q": q, "kind": "support",
                    "claim": claim, "cite": sup, "source": text_of(sup),
                    "gold": "yes"})
        out.append({"id": f"B-{q}-N", "q": q, "kind": "neighbour",
                    "claim": claim, "cite": nb, "source": text_of(nb),
                    "gold": "no"})
        out.append({"id": f"B-{q}-C", "q": q, "kind": "contradicted",
                    "claim": changed, "cite": sup, "source": text_of(sup),
                    "gold": "no"})
    return out


def all_pairs():
    return real() + built()
