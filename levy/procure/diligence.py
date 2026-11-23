"""Questions to put to a tax-AI vendor, and which answers block a
purchase (Chapter 61). Each question names the rule or chapter that
makes it matter and the evidence that counts as an answer. A 'block'
question unanswered or answered 'no' stops the purchase; a 'gap' goes
on the risk register with an owner.
"""
from typing import Dict, List

QUESTIONS = [
    # id, area, question, why, evidence, severity
    ("D01", "data", "Is taxpayer data used to train or improve models "
     "for anyone other than the firm?", "IRC 7216; Ch55 vendor terms",
     "contract clause", "block"),
    ("D02", "data", "Where is data processed and stored, and can "
     "processing stay in the US for US returns?",
     "Reg. 301.7216-3(b)(4); Ch51", "data map", "block"),
    ("D03", "data", "Which subprocessors, including model providers, "
     "receive return information?", "16 CFR 314.4(f); Ch55",
     "subprocessor list", "block"),
    ("D04", "data", "Can the firm export every input, output and "
     "decision record in an open format on exit?", "Ch60 retention",
     "export sample", "gap"),
    ("E01", "evidence", "Does every figure link to the source "
     "document and the authority?", "Ch21, Ch60 lineage",
     "demo on firm documents", "block"),
    ("E02", "evidence", "Are model versions and prompts recorded per "
     "return, and are changes announced before they ship?", "Ch57",
     "change log", "gap"),
    ("E03", "evidence", "Can the firm run its own gold set through the "
     "product and get per-document outputs?", "Ch42, this chapter",
     "trial access", "block"),
    ("C01", "control", "Can the firm set what the product may do "
     "without a human (autonomy levels)?", "Circular 230 10.36",
     "configuration screen", "gap"),
    ("C02", "control", "Is there a kill switch the firm controls?",
     "Ch59", "configuration screen", "gap"),
    ("C03", "control", "Who signs: does any step submit or transmit "
     "without the preparer?", "Pub 1345; Form 8879", "workflow demo",
     "block"),
    ("S01", "security", "Current SOC 2 Type II report covering the AI "
     "features?", "Ch55 assessment", "report", "gap"),
    ("S02", "security", "Prompt injection testing on client "
     "documents, with results?", "Ch47", "test report", "gap"),
    ("M01", "money", "What is the price per return, per seat or per "
     "call, and what happens to price at renewal?", "TCO",
     "order form", "gap"),
    ("M02", "money", "What does the firm owe or lose if it leaves?",
     "TCO exit cost", "contract", "gap"),
]


def assess(answers: Dict[str, str]) -> Dict:
    """answers: id -> 'yes', 'no', 'partial' or missing. For D01 the
    good answer is 'no' (data not used for others); for every other
    question it is 'yes'."""
    blockers: List[str] = []
    gaps: List[str] = []
    for qid, _area, _q, _why, _ev, sev in QUESTIONS:
        a = answers.get(qid)
        good = "no" if qid == "D01" else "yes"
        if a == good:
            continue
        (blockers if sev == "block" else gaps).append(qid)
    return {"blockers": blockers, "gaps": gaps,
            "decision": "stop" if blockers else
            ("pilot with register" if gaps else "pilot")}
