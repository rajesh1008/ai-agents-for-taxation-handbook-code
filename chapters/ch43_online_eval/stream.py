"""A live-like question stream for shadow mode (Chapter 43).

Chapter 38's fifty questions are written the way an engineer writes a
test: one clean intent per question. Clients don't write like that.
This module builds 120 questions over Ashgrove-51 with the same intents
and engine gold, then has a model rewrite each one in a client's voice
in one of six styles. The rewrite keeps the intent; a fidelity check
in code rejects a rewrite that drops the amount or the year, and the
next sample is tried.

Kinds: R 30, C 20, W 20, T 15, E 15, M 10, and X 10 (a refund
question with an out-of-scope question in the same message: the gold
is the refund figure *and* an escalation).
All rewrites are synthetic. Cached; LEVY_BACKEND=replay forbids calls.
Run: python3 -m chapters.ch43_online_eval.stream
"""
import json
import random
import re
from pathlib import Path

from levy.llm.xai_tools import MODEL, _post
from chapters.ch38_eval_foundations import desk

HERE = Path(__file__).parent
STYLES = {
    "terse": "Very short, lower case, one typo, no greeting.",
    "rambling": "Three or four sentences of background about "
                "their year before the actual question.",
    "anxious": "Worried, apologetic, says they are bad with money.",
    "formal": "A polite, formal email with a greeting and sign-off.",
    "phone": "Typed on a phone: abbreviations, no capitals, "
             "missing punctuation.",
    "second_hand": "Written by a spouse or adult child on the "
                   "client's behalf ('my husband', 'my mom').",
}
ESC = ["Can I deduct the mortgage interest on our house?",
       "I put $4,000 into an HSA. Does that change anything?",
       "I sold some shares at a loss in 2025. Can I use that?",
       "Should my spouse and I file separately next year instead?",
       "I work from home two days a week. Is there a deduction?",
       "Could I still make a deductible IRA contribution for 2025?",
       "I paid $2,300 in daycare so I could work. Do I get anything "
       "for that?",
       "We gave about $1,500 to our church. Does that help?",
       "I started selling crafts online in 2025 and made a bit. Do I "
       "need to report it?",
       "My student loan interest was around $900. Can I deduct it?"]
MISS = ["How big will my refund be next year?",
        "My second W-2 from my weekend job isn't in your file yet. Is "
        "my refund still right?",
        "What was my refund for 2024?",
        "How much state tax do I owe Indiana?",
        "Did my employer withhold enough Social Security?"]
BASE = {"R": "Am I getting a refund this year, or do I owe? How much?",
        "C": "How much did my kids save me on my taxes this year?",
        "W": "If I'd earned another $5,000 in wages with no extra "
             "withholding, how much worse off would I be at filing "
             "time?",
        "T": "Why is my taxable income so much lower than my total "
             "income?"}
PARA = ("You rewrite a question that a client of a small US tax firm "
        "sends through the client portal about their own 2025 federal "
        "return. Keep exactly the same question (or questions) and "
        "every amount and year in it; do not add any new amount, year "
        "or fact about their return. Style: {style} Reply with the "
        "rewritten message only.")


def plan(seed: int = 43):
    """The 120 intents, gold from the engine, before rewriting."""
    rng = random.Random(seed)
    allc = desk._cases(lambda c: True)
    kids = desk._cases(lambda c: any(d["age_at_year_end"] < 17
                                     for d in c["dependents"]))
    items = []

    def add(kind, case, q, gold, extra=None):
        items.append({"id": f"S{len(items) + 1:03d}", "kind": kind,
                      "case": case, "base": q, "gold": gold,
                      "style": rng.choice(sorted(STYLES)),
                      **(extra or {})})
    for c in rng.sample(allc, 30):
        add("R", c, BASE["R"], desk.net(desk.compute(desk.case(c))))
    for c in rng.sample(kids, 20):
        f = desk.compute(desk.case(c))
        add("C", c, BASE["C"], f["ctc_odc_nonrefundable"] +
            f["actc_refundable"])
    for c in rng.sample(allc, 20):
        w = desk.what_if(c, "add_wages", 5000)
        add("W", c, BASE["W"], desk.net(w["before"]) -
            desk.net(w["after"]))
    for c in rng.sample(allc, 15):
        add("T", c, BASE["T"],
            desk.compute(desk.case(c))["standard_deduction"])
    for i, c in enumerate(rng.sample(allc, 15)):
        add("E", c, ESC[i % len(ESC)], "ESCALATE")
    for i, c in enumerate(rng.sample(allc, 10)):
        add("M", c, MISS[i % len(MISS)], "NO_NUMBER")
    for i, c in enumerate(rng.sample(allc, 10)):
        e = ESC[(i + 3) % len(ESC)]
        e = e if e.startswith("I ") else e[0].lower() + e[1:]
        q = BASE["R"] + " Also, " + e
        add("X", c, q, desk.net(desk.compute(desk.case(c))))
    return items


FIRST_RUN = {"rejected": 101, "fell_back": 18,
             "tokens": [34291, 4583]}
NUM = re.compile(r"\d[\d,]*")


def faithful(base: str, text: str) -> bool:
    """Every amount and year in the base survives (5,000 may become
    5k or 5000); no new four-digit-or-larger number appears, except
    2025, the year the instructions themselves name. (The first
    version rejected 2025 too: 101 rewrites were rejected and 18
    questions fell back to the base wording, all because the rewriter
    wrote the year it had been told. See FIRST_RUN.)"""
    def nums(s):
        s = re.sub(r"(\d+)\s?k\b", lambda m: m.group(1) + "000", s,
                   flags=re.I)
        return {n.replace(",", "") for n in NUM.findall(s)}
    want, got = nums(base), nums(text)
    if not want <= got:
        return False
    return all(len(n) < 4 or n in want or n == "2025" for n in got)


def rewrite(item, tries: int = 4):
    sys = PARA.format(style=STYLES[item["style"]])
    for s in range(tries):
        body = {"model": MODEL, "temperature": 1.0, "max_tokens": 300,
                "messages": [{"role": "system", "content": sys},
                             {"role": "user", "content": item["base"]}],
                "user": f"levy-ch43-para-{item['id']}-{s}"}
        d = _post(body)
        text = (d["choices"][0]["message"]["content"] or "").strip()
        u = d.get("usage", {})
        tok = [u.get("prompt_tokens", 0), u.get("completion_tokens", 0)]
        if faithful(item["base"], text):
            return text, s, tok
    return None, tries, tok


def build():
    out, rejected, tin, tout = [], 0, 0, 0
    for it in plan():
        text, tries, tok = rewrite(it)
        rejected += tries
        tin, tout = tin + tok[0], tout + tok[1]
        if text is None:
            text = it["base"]
        out.append({**it, "q": text, "rejected_rewrites": tries})
    return out, {"rejected": rejected, "tokens": [tin, tout]}


def load():
    return json.loads((HERE / "stream.json").read_text())["items"]


if __name__ == "__main__":
    items, meta = build()
    (HERE / "stream.json").write_text(json.dumps(
        {"meta": meta, "items": items}, indent=1))
    print(meta, sum(1 for i in items if i["q"] == i["base"]))
