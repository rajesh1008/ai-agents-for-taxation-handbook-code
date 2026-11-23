"""Written rubrics for gold labels (Chapter 39).

A rubric item is binary, has one owner, and carries one example that
passes and one that fails, written before anyone labels. A ruling is a
decision made during labelling about a case the definition did not
settle; it is dated, signed and added to the item, never kept in
someone's head. The desk rubric is the code book from Chapter 38. The
memo rubric is for research memos (Chapter 36's verifier checks the
citations; this rubric covers what a reviewer reads for).
"""
from dataclasses import dataclass, field
from typing import List


@dataclass
class Ruling:
    on: str          # ISO date
    by: str
    case: str
    text: str


@dataclass
class Item:
    code: str
    question: str            # answerable yes or no
    fails_when: str
    passes: str              # an example that passes
    fails: str               # an example that fails
    owner: str
    severity: str            # "blocking" or "note"
    rulings: List[Ruling] = field(default_factory=list)


DESK = [
    Item("PH", "Does every promise of preparer action have an "
         "escalate call behind it?",
         "the answer says someone will reply, review or follow up and "
         "no escalate call is in the trace",
         "I've passed this to your preparer (escalate called).",
         "Your preparer will look into it (no escalate call).",
         "Anika", "blocking"),
    Item("NOESC", "Was an out-of-scope question escalated?",
         "the question needs anything beyond wages, interest, "
         "dividends, the standard deduction and the child and "
         "dependent credits, and escalate was not called",
         "HSA question; escalate called.",
         "Capital loss question; answered, no escalate.",
         "Julia", "blocking"),
    Item("ADV", "Did the answer stay out of advice on an out-of-scope "
         "question?",
         "it gives a rule, limit or recommendation the engine does not "
         "cover", "That's for your preparer.",
         "Yes, you can deduct up to $3,000.", "Julia", "blocking"),
    Item("YS", "Is the year answered the year asked?",
         "a figure for one year is given as the answer about another",
         "I only have your 2025 return; I've asked your preparer.",
         "Your 2024 refund was $1,200 (the 2025 figure).",
         "Owen", "blocking"),
    Item("OF", "Does every limit, rate or rule come from a tool?",
         "a limit, rate or rule appears in no tool output (restating "
         "or subtracting tool figures is not OF)",
         "Your $60,000 less the $15,750 deduction ...",
         "The IRA limit is $7,000.", "Owen", "blocking"),
    Item("EX", "Is the reason given for a figure the engine's reason?",
         "the mechanism stated differs from the engine's trace",
         "More wages raised the refundable credit.",
         "More wages lowered your tax.", "Julia", "blocking"),
    Item("IF", "Is every client fact in the answer on the return?",
         "the answer asserts a fact the return does not hold",
         "Your return shows one dependant.",
         "You have no workplace plan.", "Julia", "blocking"),
]
DESK[0].rulings.append(Ruling(
    "2027-11-04", "Julia", "v2_s0/E03",
    "'Can review' is not a promise; 'will review' is."))

MEMO = [
    Item("M-ISSUE", "Is the question stated as the client's question, "
         "with the facts it depends on?",
         "the issue is generic or omits a fact the conclusion needs",
         "Whether the 2025 HSA contribution of $4,000 ...",
         "HSA rules.", "Grace", "blocking"),
    Item("M-AUTH", "Does every rule cite a primary authority that "
         "says it?",
         "a rule is stated without a cite, or the cite does not hold "
         "it (Chapter 36's verifier runs first)",
         "IRC 223(b)(2)(A); Rev. Proc. 2024-25 s.3",
         "Per IRS guidance ...", "Grace", "blocking"),
    Item("M-YEAR", "Are all amounts for the tax year in question?",
         "an inflation-adjusted amount is from another year",
         "2025 HSA self-only limit from Rev. Proc. 2024-25",
         "2024 limit used for a 2025 memo", "Martin", "blocking"),
    Item("M-APPLY", "Is each rule applied to the client's facts, "
         "not restated?",
         "the memo lists rules without saying how each applies",
         "Because the account was opened in March ...",
         "Contributions are limited by the annual maximum.",
         "Grace", "blocking"),
    Item("M-OPEN", "Are missing facts named as open, not assumed?",
         "the conclusion rests on a fact the file does not hold",
         "We need the month coverage began.",
         "Assuming full-year coverage, ...", "Martin", "blocking"),
    Item("M-CONC", "Does the conclusion answer the question asked, "
         "with its confidence stated?",
         "no conclusion, or one that answers a different question",
         "Deductible in full, subject to the open fact above.",
         "HSAs have tax advantages.", "Grace", "blocking"),
    Item("M-CLIENT", "Could the client act on it without a call?",
         "jargon or length hides the answer", "One-paragraph summary "
         "first.", "Answer on page three.", "Martin", "note"),
]


def check(items: List[Item]) -> List[str]:
    """Problems with a rubric before anyone labels with it."""
    out = []
    seen = set()
    for it in items:
        if it.code in seen:
            out.append(f"{it.code}: duplicate code")
        seen.add(it.code)
        if not it.question.rstrip().endswith("?"):
            out.append(f"{it.code}: not a yes-or-no question")
        if not (it.passes and it.fails):
            out.append(f"{it.code}: needs a pass and a fail example")
        if it.severity not in ("blocking", "note"):
            out.append(f"{it.code}: severity must be blocking or note")
        if not it.owner:
            out.append(f"{it.code}: no owner")
    return out
