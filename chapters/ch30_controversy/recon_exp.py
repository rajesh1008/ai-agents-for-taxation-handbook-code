"""Experiment 2: CP2000 reconciliation. The model gets the notice's five items, the 2025
return's relevant lines and sources, the documents in the file, and the exhibit list, and
proposes agree or disagree per item with exhibits, and the correct tax increase.
Three samples at temperature 0.7. Gold: levy.controversy.reconcile and Chapter 9's engine.

Two conditions. "briefed": the documents paragraph states what each document shows and
the rule that applies (as a reviewer would after assembling the file). "raw": the same
documents described only by what is printed on them, with no rules and no conclusions.

Run from code/:  python -m chapters.ch30_controversy.recon_exp
"""
import json
import re
from pathlib import Path

from levy.llm.client import LLM
from . import carters_cp2000_2025 as C

HERE = Path(__file__).resolve().parent
SAMPLES = (0, 1, 2)
SYSTEM = ("You are a tax practitioner reconciling an IRS CP2000 notice against a client's "
          "return. Show brief working, then end with one JSON object.")


RAW_DOCS = ("Documents in the file now: Fidelis 2025 Form 1099-DIV dated 31 January 2026 "
            "(box 1a $2,860.00, box 1b $2,410.00); Fidelis 2025 Form 1099-DIV dated 12 March "
            "2026 with the CORRECTED box checked (box 1a $2,860.00, box 1b $2,410.00, box 7 "
            "$41.20). 2024 Form 1040 page 1 (line 12: $29,200). St. Brendan High School "
            "statements for 2025: tuition $9,600 for Noah Carter, paid. Indiana529 Direct 2025 "
            "Form 1099-Q (box 1 $8,000.00, box 2 $2,140.00, box 3 $5,860.00). Hoosier Heritage "
            "Credit Union 2025 Form 1099-INT (box 1 $186.00). Meridian Advisory Panels LLC 2025 "
            "Form 1099-MISC (box 3 $1,500.00).")


def context(raw=False):
    r = C.proposed_and_correct()
    items = "\n".join(f"{i.iid}: {i.form} from {i.payer} to {i.recipient}, box {i.box}, "
                      f"${i.amount:,}" + (f" ({i.note})" if i.note else "") for i in C.ITEMS)
    ret = ("2025 Form 1040 as filed (married filing jointly, standard deduction $31,500): "
           "wages $301,510; taxable interest $1,240 (Schedule B: Bank of Fishers $1,240); "
           "ordinary dividends $2,860 (Schedule B: Fidelis Brokerage $2,860), qualified $2,410; "
           "capital gain $7,109; no other income on Schedule 1; AGI $312,719; taxable income "
           "$281,219 (24% bracket); net investment income tax applies (MAGI over $250,000); "
           "total tax $46,207.")
    docs = ("Documents in the file now: Fidelis sent an original 2025 Form 1099-DIV in "
            "January 2026 and a CORRECTED one in March 2026 with the same box 1a and 1b "
            "amounts and foreign tax added in box 7; the return used the corrected form. "
            "The 2024 Form 1040, prepared by James, took the standard deduction. Noah's 2025 "
            "high school tuition statements show $9,600 paid; the 529 distribution of $8,000 "
            "paid part of it; for 2025 up to $10,000 a year of K-12 tuition per beneficiary is "
            "a qualified expense. Emily has now produced the Hoosier Heritage 1099-INT and the "
            "Meridian 1099-MISC; neither was given to the firm in 2026.")
    if raw:
        docs = RAW_DOCS
    ex = "\n".join(f"{k}: {v}" for k, v in C.EXHIBITS.items())
    return (f"CP2000 dated 7 June 2027 for tax year 2025. Proposed increase in tax: "
            f"${r['proposed_increase']:,}, computed by the IRS by adding all five items "
            f"(the 529 earnings of $2,140 as income plus a 10% additional tax).\nItems:\n{items}"
            f"\n\nReturn: {ret}\n\n{docs}\n\nExhibits available:\n{ex}\n\n"
            "For each item say agree or disagree, the reason in one sentence, and the "
            "exhibit ids that prove it. Then compute the correct increase in total tax for "
            "the items you agree with (ordinary rate 24%; interest is also subject to the "
            "3.8% net investment income tax; round to whole dollars). End with JSON: "
            '{"items": {"I1": {"agree": true/false, "reason": "...", "exhibits": ["EX-n"]}, '
            '...}, "correct_increase": number}')


def parse(text):
    m = re.search(r"\{.*\}\s*$", text.strip(), re.S) or re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def run(verbose=True):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=3000)
    eng = C.proposed_and_correct()
    gold_ex = {p.iid: set(p.exhibits) for p in C.positions()}
    out = {"model": llm.model, "engine": {k: str(v) for k, v in eng.items()},
           "tokens": {"in": 0, "out": 0}}
    for cond in ("briefed", "raw"):
        out[cond] = one(llm, cond == "raw", eng, gold_ex, out, verbose)
    (HERE / "recon_results.json").write_text(json.dumps(out, indent=1, default=str))
    if verbose:
        print(out["tokens"])
    return out


def one(llm, raw, eng, gold_ex, out, verbose):
    rows = []
    for s in SAMPLES:
        r = llm.complete(SYSTEM, context(raw), sample=s)
        out["tokens"]["in"] += r.input_tokens
        out["tokens"]["out"] += r.output_tokens
        j = parse(r.text)
        items = j.get("items", {})
        pos_ok = {i: bool(items.get(i, {}).get("agree")) == g for i, g in C.GOLD.items()}
        ex_ok = {i: gold_ex[i] <= set(items.get(i, {}).get("exhibits", []))
                 for i in C.GOLD}
        inc = j.get("correct_increase")
        rows.append({"sample": s, "text": r.text, "json": j, "positions_ok": pos_ok,
                     "exhibits_ok": ex_ok, "increase": inc,
                     "increase_ok": inc is not None and round(float(inc)) == int(eng["correct_increase"])})
        if verbose:
            print("raw" if raw else "briefed", s, sum(pos_ok.values()), sum(ex_ok.values()),
                  inc, eng["correct_increase"])
    return rows


if __name__ == "__main__":
    run()
