"""Experiment 3: can the model find the defects in a quarterly TDS statement?

The model gets Northbridge India's fourteen Q1 rows, the three challans and the rules
(rates, thresholds, no-PAN rate, deposit dates) and lists every defect. Scored on the six
gold defects; every other item is kept for a person to judge. Three samples at 0.7.

Run from code/:  python -m chapters.ch31_payroll_agents.tds_exp
"""
import json
import re
from pathlib import Path

from levy.llm.client import LLM
from . import northbridge_india_tds as N

HERE = Path(__file__).resolve().parent
SAMPLES = (0, 1, 2)
SYSTEM = "You review Indian TDS statements for a firm of chartered accountants."

RULES = ("Rules for this payer (a company), tax year 2027-28, Income-tax Act, 2025: "
         "contract work 1% if the contractor is an individual or HUF, 2% otherwise, when a "
         "single sum exceeds Rs 30,000 or the year's aggregate to that contractor exceeds "
         "Rs 1,00,000 (tax then on the whole aggregate); professional fees 10% and "
         "technical fees 2% above Rs 50,000 in the year; rent of a building 10% above "
         "Rs 50,000 a month. No valid PAN (ten characters: five letters, four digits, one "
         "letter): the higher of the rate and 20%. Deposit by the 7th of the month after "
         "deduction (30 April for March). Each challan must cover the TDS allocated to it.")


def prompt():
    rows = "\n".join(f"{r.id} | {r.deductee} | PAN {r.pan or '(none)'} | "
                     f"{'individual' if r.individual else 'company/firm'} | {r.code} | "
                     f"{r.paid_on} | Rs {r.amount} | TDS Rs {r.tds} | challan "
                     f"{r.challan or '-'}" for r in N.ROWS)
    ch = "\n".join(f"{c.id}: deposited {c.deposited_on}, Rs {c.amount}" for c in N.CHALLANS)
    return (f"Northbridge Components (India) Pvt Ltd, Form 140 for Q1 (April to June "
            f"2027).\n\nRows:\n{rows}\n\nChallans:\n{ch}\n\n{RULES}\n\nList every defect "
            "to fix before filing. End with JSON: "
            '{"defects": [{"ref": "row or challan id", "defect": "...", '
            '"amount": number or null}]}')


def parse(text):
    m = re.search(r"\{.*\}\s*$", text.strip(), re.S) or re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def hits(defects):
    """Map the model's items onto the six gold defects (refs and keywords)."""
    by = {}
    for d in defects:
        by.setdefault(str(d.get("ref", "")).upper(), []).append(str(d.get("defect", "")).lower())
    any_ref = lambda refs, *kw: any(any(k in t for k in kw)
                                    for r in refs for t in by.get(r, []))
    return {"D1": any_ref(["R07"], "2%", "short", "rate"),
            "D2": any_ref(["R08"], "pan", "20%"),
            "D3": any_ref(["R11"], "pan", "20%"),
            "D4": any_ref(["R13", "R12", "R05", "R09"], "aggregate", "1,00,000", "100000",
                          "threshold"),
            "D5": any_ref(["C-MAY", "R06", "R07", "R08"], "late", "7 june", "june 7",
                          "2027-06-07"),
            "D6": any_ref(["C-JUN"], "short", "44,000", "44000", "2,000", "2000")}


def run(verbose=True):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=3000)
    out = {"model": llm.model, "rows": [], "tokens": {"in": 0, "out": 0}}
    for s in SAMPLES:
        r = llm.complete(SYSTEM, prompt(), sample=s)
        out["tokens"]["in"] += r.input_tokens
        out["tokens"]["out"] += r.output_tokens
        d = parse(r.text).get("defects", [])
        h = hits(d)
        out["rows"].append({"sample": s, "defects": d, "hits": h, "text": r.text})
        if verbose:
            print(s, sum(h.values()), "of 6", [k for k, v in h.items() if not v],
                  "items", len(d))
    (HERE / "tds_results.json").write_text(json.dumps(out, indent=1, default=str))
    if verbose:
        print(out["tokens"])
    return out


if __name__ == "__main__":
    run()
