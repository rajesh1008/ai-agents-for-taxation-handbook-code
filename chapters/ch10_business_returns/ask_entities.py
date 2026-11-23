"""Experiment: which return, and when? A model and the rules on ten entities (tax year 2025).

Run from code/:  python -m chapters.ch10_business_returns.ask_entities [--backend replay]
"""
import argparse, json, re

from levy.core.money import D
from levy.entities.forms import Entity, return_for, due_date
from levy.llm.client import LLM

CASES = [
    ("A single-member LLC owned by one individual; no elections.",
     Entity("a", "llc", 1)),
    ("A single-member LLC owned by one individual that filed Form 2553 effective 1 Jan 2025.",
     Entity("b", "llc", 1, elected_2553_s=True)),
    ("An LLC with two individual members; no elections.", Entity("c", "llc", 2)),
    ("An LLC with two individual members that filed Form 8832 electing to be taxed as a "
     "corporation; no S election.", Entity("d", "llc", 2, elected_8832_corp=True)),
    ("A state-law corporation with Form 2553 in effect.", Entity("e", "corporation", 3, elected_2553_s=True)),
    ("A state-law corporation with no elections.", Entity("f", "corporation", 40)),
    ("An Indiana LLC owned 50/50 by a married couple who file jointly; no elections.",
     Entity("g", "llc", 2)),
    ("A single-member LLC owned by a C corporation; no elections.",
     Entity("h", "llc", 1, owner_type="corporation")),
    ("A 501(c)(3) charity with gross receipts of $180,000 and total assets of $300,000.",
     Entity("i", "exempt", gross_receipts=D(180000), total_assets=D(300000))),
    ("A 501(c)(3) charity with gross receipts normally of $38,000.",
     Entity("j", "exempt", gross_receipts=D(38000))),
]

SYSTEM = ("You are a US tax preparer. For a calendar-year entity and tax year 2025, say which "
          "federal return reports its income and the original (unextended) due date. Answer only "
          'JSON: {"form": one of "1040 Schedule C", "1065", "1120", "1120-S", '
          '"owner\'s 1120 (disregarded)", "990", "990-EZ", "990-N"; "due": "YYYY-MM-DD"}.')


def run(backend="xai", verbose=True):
    llm = LLM(backend=backend)
    rows, form_ok, due_ok = [], 0, 0
    for text, e in CASES:
        gold_form = return_for(e)
        gold_form = "1040 Schedule C" if gold_form.startswith("1040") else gold_form
        gold_due = due_date(gold_form).isoformat()
        res = llm.complete(SYSTEM, text)
        v = json.loads(re.search(r"\{.*\}", res.text, re.S).group(0))
        f_ok, d_ok = v.get("form") == gold_form, v.get("due") == gold_due
        form_ok += f_ok
        due_ok += d_ok
        rows.append((text, gold_form, gold_due, v.get("form"), v.get("due")))
        if verbose:
            print(f"{'OK ' if f_ok else 'XX '}{'OK ' if d_ok else 'XX '}{gold_form:<28}{gold_due}"
                  f"  model: {v.get('form')} {v.get('due')}  | {text[:60]}")
    if verbose:
        print(f"form {form_ok}/{len(CASES)}, due date {due_ok}/{len(CASES)}")
    return rows, form_ok, due_ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="xai")
    run(ap.parse_args().backend)
