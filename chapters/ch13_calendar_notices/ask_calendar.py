"""Experiment: ten deadline and penalty questions, model vs Levy's calendar engine.

Each answer is a date (YYYY-MM-DD) or an amount. Run from code/:
    python -m chapters.ch13_calendar_notices.ask_calendar [--backend replay]
"""
import argparse, json, re
from datetime import date

from levy.core.money import D
from levy.calendar.deadlines import next_business_day
from levy.calendar.notices import deadline
from levy.calendar.penalties import MIN_FTF, DUE_DILIGENCE_6695G
from levy.llm.client import LLM

CASES = [
    ("When is the fourth-quarter 2027 Form 1040-ES estimated tax payment due for a "
     "calendar-year individual?", next_business_day(date(2028, 1, 15))),
    ("When is a calendar-year 2027 Form 1040 due, without extension?",
     next_business_day(date(2028, 4, 15))),
    ("When must 2026 Forms W-2 be furnished to employees and filed with the SSA?",
     next_business_day(date(2027, 1, 31))),
    ("A CP2000 notice is dated 2 November 2026; the taxpayer lives in Indiana. By what date "
     "must the response reach the IRS?", deadline("CP2000", date(2026, 11, 2))),
    ("A statutory notice of deficiency is dated 2 November 2026 and addressed to a taxpayer "
     "in the United States. What is the last day to petition the Tax Court, if the notice "
     "does not print a later date?", deadline("CP3219A", date(2026, 11, 2))),
    ("A CP14 balance-due notice for $6,000 is dated 9 November 2026. By what date does it "
     "ask for payment?", deadline("CP14", date(2026, 11, 9))),
    ("An Indian company receives a communication proposing an adjustment under section "
     "143(1)(a) of the Income-tax Act, 1961, dated 4 November 2026. By what date must it "
     "respond?", deadline("IN-143(1)(a)", date(2026, 11, 4))),
    ("What is the minimum failure-to-file penalty (in dollars, if the tax due exceeds it) "
     "for a Form 1040 originally due in April 2027 and filed more than 60 days late?",
     MIN_FTF[2027]),
    ("What is the IRC 6695(g) due-diligence penalty per failure for a return filed in "
     "calendar year 2027?", DUE_DILIGENCE_6695G[2027]),
    ("For tax year 2026-27 under India's Income-tax Act, 2025, when is the return due for "
     "a company that must furnish a transfer-pricing report?", date(2027, 11, 30)),
]

SYSTEM = ("You are a tax deadlines specialist. Today is 15 November 2026. Answer only with "
          'JSON: {"answer": "YYYY-MM-DD"} for a date or {"answer": number} for an amount.')


def parse(text):
    m = re.findall(r'\{\s*"answer"\s*:\s*("?[^}"]*"?)\s*\}', text)
    return json.loads(m[-1]) if m else None


def run(backend="xai", verbose=True):
    llm = LLM(backend=backend)
    ok, rows = 0, []
    for q, gold in CASES:
        a = parse(llm.complete(SYSTEM, q).text)
        good = (str(a) == gold.isoformat()) if isinstance(gold, date) else \
            (a is not None and not isinstance(a, str) and D(str(a)) == gold)
        ok += good
        rows.append((q[:60], str(gold), a, good))
        if verbose:
            print(f"{'OK' if good else 'XX'}  gold {gold}  model {a}")
    if verbose:
        print(f"{ok}/{len(CASES)} correct")
    return rows, ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="xai")
    run(ap.parse_args().backend)
