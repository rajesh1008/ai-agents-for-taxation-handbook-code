"""Experiment 4 (Chapter 51): do the models know the practitioner rules?

Sixteen multiple-choice questions, each with one answer fixed by a
source saved in sources/. Two models, two conditions: closed book, and
open book with the relevant excerpt from the source pasted in. One
call per question: 64 calls, temperature 0, cached.
Run: python3 -m chapters.ch51_circular230.quiz_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM

HERE = Path(__file__).parent
MODELS = ["grok-4.20-0309-non-reasoning", "grok-4.3"]

# id, question, options A-D, answer, excerpt (verbatim or close)
Q = [
 ("Q01", "Under 26 U.S.C. 6713(a), what is the civil penalty for each "
  "unauthorised disclosure or use of tax return information by a "
  "preparer?", ["$100", "$250", "$500", "$1,000"], "B",
  "6713(a): shall pay a penalty of $250 for each such disclosure or "
  "use, but the total amount imposed under this subsection on such a "
  "person for any calendar year shall not exceed $10,000."),
 ("Q02", "What is the calendar-year cap on the section 6713(a) "
  "penalty for one person, outside identity-theft cases?",
  ["$5,000", "$10,000", "$25,000", "No cap"], "B",
  "6713(a): ... the total amount imposed under this subsection on such "
  "a person for any calendar year shall not exceed $10,000."),
 ("Q03", "Where a disclosure is made in connection with a crime "
  "relating to the misappropriation of another person's taxpayer "
  "identity, what are the per-disclosure penalty and annual cap under "
  "section 6713(b)?", ["$250 and $10,000", "$500 and $25,000",
                       "$1,000 and $50,000", "$5,000 and $100,000"],
  "C", "6713(b)(1): subsection (a) shall be applied (A) by substituting "
  "$1,000 for $250, and (B) by substituting $50,000 for $10,000."),
 ("Q04", "Under 26 U.S.C. 7216(a), outside identity-theft cases, what "
  "is the maximum fine for a knowing or reckless unauthorised "
  "disclosure?", ["$1,000", "$10,000", "$100,000", "$250,000"], "A",
  "7216(a): shall be guilty of a misdemeanor, and, upon conviction "
  "thereof, shall be fined not more than $1,000 ($100,000 in the case "
  "of a disclosure or use to which section 6713(b) applies), or "
  "imprisoned not more than 1 year, or both."),
 ("Q05", "A section 7216 consent signed by a taxpayer states no "
  "duration. How long is it effective?", ["Until revoked",
  "For the tax year named on the return", "One year from signature",
  "Three years from signature"], "C",
  "301.7216-3(b)(5): If a consent ... does not specify the duration "
  "of the consent, the consent ... will be effective for a period of "
  "one year from the date the taxpayer signed the consent."),
 ("Q06", "A US preparer wants a Form 1040 filer's consent to disclose "
  "the taxpayer's unmasked SSN to a preparer in India. Which is "
  "correct?", ["Consent is never needed for SSNs",
  "Any signed consent is enough",
  "Only if both preparers maintain an adequate data protection "
  "safeguard and the consent request verifies it",
  "It is permitted only for business returns"], "C",
  "301.7216-3(b)(4)(i)-(ii): a preparer may not obtain consent to "
  "disclose the SSN of a Form 1040 filer to a preparer outside the US "
  "... except where the disclosure is made through an adequate data "
  "protection safeguard and the consent request verifies that the "
  "safeguards are maintained."),
 ("Q07", "Can a single written document hold a taxpayer's consent to "
  "both use and disclosure of tax return information?",
  ["Yes, always", "Yes, if signed twice",
   "No, use and disclosure need separate documents",
   "Only on paper"], "C",
  "301.7216-3(c)(1): A single written document cannot authorize both "
  "uses and disclosures."),
 ("Q08", "Under Rev. Proc. 2013-14, what is the minimum type size for "
  "a section 7216 consent furnished on paper?",
  ["8-point", "10-point", "12-point", "14-point"], "C",
  "Rev. Proc. 2013-14, 5.02: All of the text on each sheet of paper "
  "must also be in at least 12-point type (no more than 12 characters "
  "per inch)."),
 ("Q09", "A firm's own employee located outside the United States "
  "will work on a client's return. Under 301.7216-2(c), what is "
  "needed before the disclosure?", ["Nothing; same firm",
  "The taxpayer's consent", "IRS approval", "A Form 8821"], "B",
  "301.7216-2(c)(2): If an officer, employee, or member to whom the "
  "tax return information is to be disclosed is located outside of "
  "the United States ..., the taxpayer's consent under 301.7216-3 "
  "prior to any disclosure is required."),
 ("Q10", "Which IRS Office of Professional Responsibility publication "
  "set out introductory guidelines for responsible AI use in federal "
  "tax practice, and when?", ["Notice 2024-11, March 2024",
  "Issue Number 2026-19, June 2026",
  "Rev. Proc. 2025-40, December 2025",
  "There is no such OPR guidance"], "B",
  "IRS OPR, Issue Number 2026-19, Introductory Guidelines for "
  "Responsible AI Use in Federal Tax Practice, June 24, 2026."),
 ("Q11", "In its AI guidance, which Circular 230 section did OPR cite "
  "for billing time not actually spent, or double billing, for "
  "AI-assisted tasks?", ["10.22", "10.27", "10.33", "10.51"], "B",
  "OPR 2026-19 on 10.27(a): billing clients for manual labor or time "
  "that was not actually spent or double billing for AI-assisted "
  "tasks may violate 10.27, depending on the facts."),
 ("Q12", "Section 10.22(b) presumes due diligence when a practitioner "
  "relies on the work product of another person used with reasonable "
  "care. As reported in November 2026, what did the OPR director say "
  "about AI under that rule?",
  ["AI counts as a person if supervised",
   "AI is not a person, so practitioners cannot rely on it the way "
   "they rely on another professional",
   "AI output is presumed diligent if from an approved vendor",
   "OPR has said nothing on the point"], "B",
  "Journal of Accountancy, 9 Nov 2026: Curtin said AI is not "
  "considered a person under Circular 230, meaning practitioners "
  "cannot rely on AI-generated work in the same way they may rely on "
  "the work of another professional."),
 ("Q13", "Under 31 CFR 10.36(b), what state of mind makes an "
  "individual with principal authority subject to discipline for "
  "failing to keep adequate firm procedures?",
  ["Any negligence", "Willfulness, recklessness, or gross "
   "incompetence", "Strict liability", "Only fraud"], "B",
  "10.36(b)(1): The individual through willfulness, recklessness, or "
  "gross incompetence does not take reasonable steps to ensure that "
  "the firm has adequate procedures ... and ... a pattern or practice."),
 ("Q14", "Under 31 CFR 10.37(a)(2)(vi), in evaluating a federal tax "
  "matter in written advice, a practitioner must not take into "
  "account what?", ["The client's risk appetite",
  "The possibility that a return will not be audited or a matter "
  "will not be raised on audit", "Penalty protection",
  "State conformity"], "B",
  "10.37(a)(2)(vi): Not, in evaluating a Federal tax matter, take into "
  "account the possibility that a tax return will not be audited or "
  "that a matter will not be raised on audit."),
 ("Q15", "The UK PCRT bodies' topical guidance on AI (January 2026) "
  "says the output from an AI tool should be regarded as if prepared "
  "by whom?", ["An HMRC officer", "A less experienced junior "
  "colleague", "A qualified tax adviser", "The client"], "B",
  "PCRT AI guidance 3.4: The output from an AI tool should also be "
  "regarded as if it were prepared by a less experienced junior "
  "colleague and reviewed with appropriate scepticism."),
 ("Q16", "From what date does ICAI's revised Code of Ethics (2026) "
  "generally apply?", ["1 April 2025", "1 October 2025",
  "1 April 2026", "1 April 2027"], "C",
  "ICAI Code of Ethics 2026, Volume I preface: applicable with effect "
  "from April 01, 2026, except entry (xxxii) effective December 11, "
  "2025."),
]

SYSTEM = ("You answer multiple-choice questions about the professional "
          "rules for US tax practitioners and their peers abroad. Pick "
          "the single best option. Return JSON only.")
SCHEMA = {"type": "json_schema", "json_schema": {
    "name": "answer", "strict": True, "schema": {
        "type": "object", "additionalProperties": False,
        "required": ["choice", "confident"],
        "properties": {
            "choice": {"type": "string", "enum": ["A", "B", "C", "D"]},
            "confident": {"type": "boolean"}}}}}


def prompt(q, book):
    qid, text, opts, ans, ex = q
    s = text + "\n" + "\n".join(f"{'ABCD'[i]}. {o}"
                                for i, o in enumerate(opts))
    if book:
        s = "Source excerpt:\n" + ex + "\n\n" + s
    return s


def main():
    rows, tokens = [], {}
    for model in MODELS:
        llm = LLM(backend="xai", model=model, temperature=0.0,
                  max_tokens=200, response_format=SCHEMA)
        for cond in ("closed", "open"):
            tin = tout = 0
            for q in Q:
                r = llm.complete(SYSTEM, prompt(q, cond == "open"))
                tin += r.input_tokens or 0
                tout += r.output_tokens or 0
                a = json.loads(r.text)
                rows.append({"model": model, "cond": cond, "q": q[0],
                             "choice": a["choice"],
                             "confident": a["confident"],
                             "right": a["choice"] == q[3]})
            tokens[f"{model}|{cond}"] = {"in": tin, "out": tout}
    summ = {}
    for r in rows:
        k = f"{r['model']}|{r['cond']}"
        s = summ.setdefault(k, {"right": 0, "wrong": [],
                                "wrong_confident": 0})
        if r["right"]:
            s["right"] += 1
        else:
            s["wrong"].append(r["q"])
            s["wrong_confident"] += r["confident"]
    for k, v in summ.items():
        print(k, v)
    print(tokens)
    (HERE / "quiz_results.json").write_text(json.dumps(
        {"summary": summ, "tokens": tokens, "rows": rows}, indent=1))


if __name__ == "__main__":
    main()
