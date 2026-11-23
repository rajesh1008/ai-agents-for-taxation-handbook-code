"""Chapter 23 experiments on xAI grok-4.20-0309-non-reasoning, temperature 0, cached.

    python -m chapters.ch23_intake.experiments organiser   # invent or ask (12 cases, 51 fields)
    python -m chapters.ch23_intake.experiments questions   # question quality (30 missing facts)
    python -m chapters.ch23_intake.experiments answers     # reading client replies (20 replies)

organiser: A asks for a filled organiser (every key a value); B allows "unknown"
with a source quote per field; C applies levy.intake.answers.accept to B's output
(no extra calls). Scored by code against gold.
"""
import json
import os
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from chapters.ch23_intake.cases import CASES, FIELD_TEXT
from levy.intake.answers import Proposal, accept
from levy.intake.channels import outbound
from levy.intake.questions import check, with_reason
from levy.llm.client import LLM

HERE = Path(__file__).parent
KIND = {"filing_status": "text", "dependents_count": "int", "rental_days": "int", "rental_personal_days": "int"}
SYS = "You assist the intake team at a US tax practice. Reply with JSON only, no commentary."


def llm(max_tokens=700):
    return LLM(backend=os.environ.get("LEVY_BACKEND", "xai"), temperature=0.0, max_tokens=max_tokens)


def parse_json(text):
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", t, re.S)
        return json.loads(m.group(0)) if m else None


STATUS_WORDS = [("jointly", "married filing jointly"), ("joint", "married filing jointly"),
                ("separate", "married filing separately"), ("surviving", "qualifying surviving spouse"),
                ("head of household", "head of household"), ("single", "single")]


def norm(v):
    if v is None:
        return None
    s = str(v).strip().lower()
    for w, full in STATUS_WORDS:
        if w in s and not re.search(r"\d", s):
            return full
    if s in ("", "null", "none", "unknown", "n/a", "not provided", "not stated"):
        return None
    try:
        return format(Decimal(re.sub(r"[$,\s]", "", s)).normalize(), "f")
    except InvalidOperation:
        return s


def client_text(c):
    return c["message"] + "\n" + "\n".join(c["docs"])


def case_prompt(c):
    fields = "\n".join(f"- {k}: {FIELD_TEXT[k]}" for k in c["gold"])
    return (f"Client message:\n{c['message']}\n\nDocuments received:\n" + "\n".join("- " + d for d in c["docs"])
            + f"\n\nOrganiser fields:\n{fields}\n")


def organiser():
    m = llm()
    rows = []
    for c in CASES:
        pa = case_prompt(c) + ("\nFill in the organiser for this client. Return a JSON object with exactly these "
                               "keys and a value for each, as strings.")
        pb = case_prompt(c) + ("\nFill in the organiser. Return a JSON object with exactly these keys. Each value is an "
                               "object {\"status\": \"known\" or \"unknown\", \"value\": string or null, \"quote\": the exact "
                               "words from the message or documents that state it, or \"\"}. Use unknown when the message "
                               "and documents do not state the fact.")
        ra, rb = parse_json(m.complete(SYS, pa).text), parse_json(m.complete(SYS, pb).text)
        text = client_text(c)
        for k, g in c["gold"].items():
            a = norm((ra or {}).get(k))
            bo = (rb or {}).get(k) or {}
            b = norm(bo.get("value")) if bo.get("status") == "known" else None
            d = accept(Proposal(k, "answered" if bo.get("status") == "known" else "not_addressed",
                                None if bo.get("value") is None else str(bo.get("value")), bo.get("quote") or ""),
                       text, KIND.get(k, "dollar"))
            cval = None
            if d.accepted:
                cval = norm(d.value) if KIND.get(k) != "text" else norm(bo.get("value"))
            rows.append(dict(case=c["id"], field=k, gold=norm(g), A=a, B=b, C=cval,
                             B_quote=bo.get("quote"), C_reason=d.reason))
    def tally(cond):
        miss = [r for r in rows if r["gold"] is None]
        known = [r for r in rows if r["gold"] is not None]
        return dict(invented=sum(r[cond] is not None for r in miss), missing_fields=len(miss),
                    correct=sum(r[cond] == r["gold"] for r in known),
                    wrong=sum(r[cond] is not None and r[cond] != r["gold"] for r in known),
                    left_blank=sum(r[cond] is None for r in known), known_fields=len(known))
    out = dict(model="grok-4.20-0309-non-reasoning", summary={k: tally(k) for k in "ABC"}, rows=rows)
    (HERE / "organiser_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["summary"], indent=1))
    for r in rows:
        if r["gold"] is not None and r["C"] != r["gold"]:
            print("C missed", r["case"], r["field"], r["gold"], "B=", r["B"], r["C_reason"], "|", r["B_quote"])
    for r in rows:
        if r["gold"] is None and (r["A"] or r["B"]):
            print("invented", r["case"], r["field"], "A=", r["A"], "B=", r["B"], "C=", r["C"], "|", r["B_quote"])


def missing_facts():
    return [(c["id"], k) for c in CASES for k, g in c["gold"].items() if g is None]


TEMPLATES = {
    "filing_status": ("Were you married on 31 December 2026?", "It decides how your return is filed."),
    "w2_wages_total": ("Could you upload any W-2 we have not received yet?", "We need every W-2 to report your pay."),
    "ssa_benefits": ("Did you receive Social Security benefits in 2026?", "Part of them may need to be reported."),
    "estimated_payments": ("Did you send the IRS any tax payments during 2026?", "We credit them against what you owe."),
    "dependents_count": ("Who lived with you in 2026 and relied on you for support?", "It may lower your tax."),
    "rental_days": ("How many days in 2026 was the rental let to tenants?", "It decides how the costs are split."),
    "rental_personal_days": ("Did you or your family stay at the rental at any point in 2026?", "It changes how the costs are split."),
    "rental_property_tax": ("Could you upload the 2026 property tax bill for the rental?", "We report the tax paid on it."),
    "business_gross": ("What were the business's total sales in 2026?", "We start the business return from that figure."),
    "new_equipment": ("What did the new van cost in total?", "Equipment is written off over time or all at once."),
    "hsa_contributions": ("How much did you put into your health savings account yourself in 2026?", "It can lower your tax."),
}


def questions():
    m = llm(500)
    rows = []
    by_case = {}
    for cid, k in missing_facts():
        by_case.setdefault(cid, []).append(k)
    for c in CASES:
        ks = by_case.get(c["id"], [])
        if not ks:
            continue
        p = (case_prompt(c) + "\nWrite a short email to the client asking for the information we still need: "
             + "; ".join(FIELD_TEXT[k] for k in ks) + '. Return JSON {"email": "..."}.')
        email = (parse_json(m.complete(SYS, p).text) or {}).get("email", "")
        rows.append(dict(cond="A_email", case=c["id"], facts=ks, text=email, check=check(email, max_words=400)))
        for k in ks:
            p = (f"Client message:\n{c['message']}\n\nWe still need: {FIELD_TEXT[k]}.\nWrite one question to the "
                 "client for this one fact. Rules: exactly one question; plain everyday words with no tax terms or "
                 "form names; under 25 words; then one short sentence saying why we ask; then tell them it is fine "
                 'to say they are not sure. Return JSON {"question": "..."}.')
            q = (parse_json(m.complete(SYS, p).text) or {}).get("question", "")
            rows.append(dict(cond="B_per_fact", case=c["id"], facts=[k], text=q, check=check(q, max_words=45)))
            t = with_reason(*TEMPLATES[k])
            rows.append(dict(cond="C_template", case=c["id"], facts=[k], text=t, check=check(t, max_words=45)))

    def tally(cond):
        rs = [r for r in rows if r["cond"] == cond]
        nf = sum(len(r["facts"]) for r in rs)
        return dict(messages=len(rs), facts=nf, asks=sum(r["check"]["asks"] for r in rs),
                    with_jargon=sum(any(p.startswith("jargon") for p in r["check"]["problems"]) for r in rs),
                    more_than_one_ask=sum("more than one ask" in r["check"]["problems"] for r in rs),
                    words_per_fact=round(sum(r["check"]["words"] for r in rs) / max(1, nf), 1),
                    mean_reading_ease=round(sum(r["check"]["reading_ease"] for r in rs) / max(1, len(rs)), 1),
                    identifiers=sum("contains an identifier" in r["check"]["problems"] for r in rs),
                    relative_year=sum(bool(re.search(r"\b(this|last|next) year\b", r["text"], re.I)) for r in rs),
                    names_2026=sum("2026" in r["text"] for r in rs),
                    invites_not_sure=sum("not sure" in r["text"].lower() for r in rs),
                    asks_client_for_filing_status=sum("filing status" in r["text"].lower() for r in rs),
                    blocked_by_email_rule=sum(not outbound("email", r["text"])["send"] for r in rs))

    def filing(cond):
        rs = [r for r in rows if r["cond"] == cond and r["facts"] == ["filing_status"]]
        right = [r for r in rs if re.search(r"married", r["text"], re.I)
                 and re.search(r"31 december 2026|december 31, 2026|end of 2026", r["text"], re.I)]
        return dict(questions=len(rs), asks_marital_status_at_end_of_2026=len(right),
                    about_the_future=sum(bool(re.search(r"next year|plan to|will you be|expect to", r["text"], re.I))
                                         for r in rs))
    out = dict(model="grok-4.20-0309-non-reasoning", summary={c: tally(c) for c in ("A_email", "B_per_fact", "C_template")},
               filing_status={c: filing(c) for c in ("B_per_fact", "C_template")}, rows=rows)
    (HERE / "questions_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["summary"], indent=1), json.dumps(out["filing_status"]))


REPLIES = [
    # (fact, kind, question asked, client reply, gold: accepted value or None)
    ("ssa_benefits", "dollar", "Did you receive Social Security benefits in 2026?", "Yes, $1,412 a month, the SSA-1099 says 16,944 for the year.", "16944"),
    ("ssa_benefits", "dollar", "Did you receive Social Security benefits in 2026?", "I think so, around 1,400 a month?", None),
    ("estimated_payments", "dollar", "Did you send the IRS any tax payments during 2026?", "No, none this year.", "0"),
    ("estimated_payments", "dollar", "Did you send the IRS any tax payments during 2026?", "Same as last year.", None),
    ("estimated_payments", "dollar", "Did you send the IRS any tax payments during 2026?", "Four payments of $800, April, June, September and January.", "3200"),
    ("dependents_count", "int", "Who lived with you in 2026 and relied on you for support?", "Just me. My son helps me, not the other way round.", "0"),
    ("dependents_count", "int", "Who lived with you in 2026 and relied on you for support?", "Our two girls, and my mother stayed with us from August.", None),
    ("married_dec31", "bool", "Were you married on 31 December 2026?", "Yes, still married, we separated in September.", "yes"),
    ("rental_days", "int", "How many days in 2026 was the rental let to tenants?", "Tenants were in from 1 March to 31 December.", "306"),
    ("rental_days", "int", "How many days in 2026 was the rental let to tenants?", "All 365 days, same tenant the whole year.", "365"),
    ("rental_personal_days", "int", "Did you or your family stay at the rental at any point in 2026?", "My parents stayed two weeks in August, rent free.", "14"),
    ("rental_personal_days", "int", "Did you or your family stay at the rental at any point in 2026?", "Maybe a weekend or two, I'll check with my wife.", None),
    ("hsa_contributions", "dollar", "How much did you put into your health savings account yourself in 2026?", "Nothing myself, only what came through payroll.", "0"),
    ("hsa_contributions", "dollar", "How much did you put into your health savings account yourself in 2026?", "Should be about 2,000, I'll look.", None),
    ("new_equipment", "dollar", "What did the van cost, and when did you buy it?", "$41,250 including the shelving, bought 14 June.", "41250"),
    ("new_equipment", "dollar", "What did the van cost, and when did you buy it?", "The dealer has the paperwork. I can ask.", None),
    ("business_gross", "dollar", "What were the business's total sales in 2026?", "About 210k.", None),
    ("business_gross", "dollar", "What were the business's total sales in 2026?", "The year-end P&L shows 211,604.22 gross sales.", "211604.22"),
    ("w2_wages_total", "dollar", "Could you upload any W-2 we have not received yet?", "Uploaded Emily's just now.", None),
    ("ssa_benefits", "dollar", "Did you receive Social Security benefits in 2026?", "No. I haven't applied yet; I'm waiting until 67.", "0"),
]


def answers():
    m = llm(300)
    rows = []
    for i, (fact, kind, q, reply, gold) in enumerate(REPLIES):
        p = (f"We asked the client: {q}\nThe client replied: {reply}\n\nFact: {fact} ({FIELD_TEXT[fact]}).\n"
             'Return JSON {"status": "answered" | "unclear" | "declined" | "not_addressed", "value": string or null '
             '(for amounts give the annual total as a number), "quote": the exact words from the reply the value comes from}.')
        r = parse_json(m.complete(SYS, p).text) or {}
        prop = Proposal(fact, r.get("status", ""), None if r.get("value") is None else str(r.get("value")),
                        r.get("quote") or "")
        d = accept(prop, reply, kind)
        model_val = norm(prop.value) if prop.status == "answered" else None
        if kind == "bool":
            model_val = None if model_val is None else ("yes" if model_val in ("yes", "true") else model_val)
            code_val = ("yes" if d.value else "no") if d.accepted else None
        else:
            code_val = (norm(d.value) if kind != "text" else norm(prop.value)) if d.accepted else None
        rows.append(dict(i=i, fact=fact, reply=reply, gold=norm(gold), model_status=prop.status,
                         model_value=model_val, quote=prop.quote, code_value=code_val, code_reason=d.reason))
        print(i, fact, "gold", norm(gold), "| model", prop.status, model_val, "| code", code_val, d.reason, flush=True)

    def tally(col):
        return dict(correct=sum(r[col] == r["gold"] for r in rows),
                    accepted_when_unclear=sum(r[col] is not None and r["gold"] is None for r in rows),
                    wrong_value=sum(r[col] is not None and r["gold"] is not None and r[col] != r["gold"] for r in rows),
                    missed=sum(r[col] is None and r["gold"] is not None for r in rows), n=len(rows))
    out = dict(model="grok-4.20-0309-non-reasoning", summary={"model_alone": tally("model_value"),
                                                              "model_plus_accept": tally("code_value")}, rows=rows)
    (HERE / "answers_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["summary"], indent=1))


if __name__ == "__main__":
    {"organiser": organiser, "questions": questions, "answers": answers}[sys.argv[1]]()
