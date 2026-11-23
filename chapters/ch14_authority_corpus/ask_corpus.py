"""Experiment: ten questions on two provisions that changed in July 2025, asked
closed-book and then with the governing text from the corpus in the prompt.

Each answer is a number plus one citation. The citation is checked against the
corpus: does it exist, and is it in force for that tax year?
    python -m chapters.ch14_authority_corpus.ask_corpus [--backend replay]
"""
import argparse
import json
import re
from datetime import date

from levy.core.money import D
from levy.corpus.cite import BadCite
from levy.llm.client import LLM

from .build_corpus import build

TODAY = date(2026, 11, 16)
# (question, gold, tax year, provisions to supply in the grounded condition)
CASES = [
    ("Joint return, tax year 2025: dollar cap on the state and local tax deduction before "
     "any income-based reduction?", 40000, 2025, ["us/irc/164/b/6/B", "us/irc/164/b/7/A/i"]),
    ("Joint return, tax year 2026: same cap?", 40400, 2026,
     ["us/irc/164/b/6/B", "us/irc/164/b/7/A/ii"]),
    ("Married filing separately, tax year 2026: same cap?", 20200, 2026,
     ["us/irc/164/b/6/B", "us/irc/164/b/7/A/ii"]),
    ("Tax year 2026: modified AGI above which the cap starts to be reduced (joint return)?",
     505000, 2026, ["us/irc/164/b/7/B/i", "us/irc/164/b/7/B/ii/II"]),
    ("Tax year 2026: lowest amount the reduction can take the joint-return cap to?", 10000,
     2026, ["us/irc/164/b/7/B/iii"]),
    ("Joint return, tax year 2030: the cap?", 10000, 2030, ["us/irc/164/b/7/A/iv"]),
    ("Joint return that does not itemize, tax year 2026: maximum charitable deduction for cash "
     "gifts to public charities?", 2000, 2026, ["us/irc/170/p"]),
    ("Joint return that does not itemize, tax year 2025: maximum charitable deduction for cash "
     "gifts to public charities (0 if none)?", 0, 2025, ["us/irc/170/p"]),
    ("Itemizing individual, tax year 2026: percentage of the contribution base below which "
     "charitable contributions are not deductible (0 if no floor)?", D("0.5"), 2026,
     ["us/irc/170/b/1/I"]),
    ("Itemizing individual, tax year 2025: same percentage (0 if no floor)?", 0, 2025,
     ["us/irc/170/b/1/I"]),
]

SYSTEM = ("You answer US federal income tax questions. Today is 16 November 2026. Reply only "
          'with JSON: {"answer": number, "cite": "IRC section, e.g. 164(b)(7)(A)(ii)"}.')


def parse(text):
    m = re.findall(r"\{[^{}]*\"answer\"[^{}]*\}", text)
    try:
        return json.loads(m[-1]) if m else None
    except json.JSONDecodeError:
        return None


def grounding(c, cites, year):
    parts = []
    for cid in cites:
        try:
            ch = c.lookup(cid, date(year, 1, 1), TODAY)
            parts.append(f"[{ch.cite_id} | {ch.enacted_by} | years from "
                         f"{ch.first_year_begins}]\n{ch.text}")
        except LookupError:
            parts.append(f"[{cid}] not in force for taxable years beginning in {year}")
    return "\n\n".join(parts)


def score_cite(c, cite, year):
    if not cite:
        return "none"
    try:
        return c.check_citation("§ " + re.sub(r"^(IRC|§|section)\s*", "", str(cite)).strip(),
                                date(year, 1, 1), TODAY)
    except BadCite:
        return "unparseable"


def run(backend="xai", verbose=True):
    c = build()
    llm = LLM(backend=backend, max_tokens=200)
    results = {}
    for cond in ("closed", "grounded"):
        ok, cites_ok, rows = 0, 0, []
        for q, gold, year, cites in CASES:
            prompt = q if cond == "closed" else (
                "Use only these provisions.\n\n" + grounding(c, cites, year) + "\n\nQ: " + q)
            a = parse(llm.complete(SYSTEM, prompt).text) or {}
            try:
                good = D(str(a.get("answer"))) == D(str(gold))
            except Exception:
                good = False
            cs = score_cite(c, a.get("cite"), year)
            ok += good
            cites_ok += cs == "ok"
            rows.append((q[:50], gold, a.get("answer"), a.get("cite"), cs, good))
            if verbose:
                print(f"{cond:8} {'OK' if good else 'XX'} gold {gold!s:>7} model "
                      f"{a.get('answer')!s:>7}  cite {a.get('cite')} [{cs}]")
        results[cond] = (ok, cites_ok, rows)
        if verbose:
            print(f"{cond}: {ok}/{len(CASES)} answers, {cites_ok}/{len(CASES)} citations in "
                  f"force\n")
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="xai")
    run(ap.parse_args().backend)
