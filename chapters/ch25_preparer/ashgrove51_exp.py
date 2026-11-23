"""Ashgrove-51 three ways, as Chapter 9 promised: who should do the arithmetic?

  v0_json          Chapter 2's Levy v0 prompt, facts as JSON, model computes 16 fields
  model_computes   the same facts written as documents (W-2, 1099 boxes, organiser), model computes
  model_factsheet  as model_computes, plus Chapter 2's TY2025 fact sheet
  model_extracts   model reads the documents and returns facts as JSON; the engine computes
  code             facts parsed by code (identity); the engine computes (consistency check)

xAI grok-4.20-0309-non-reasoning, temperature 0, cached.
    python -m chapters.ch25_preparer.ashgrove51_exp
"""
import json
import os
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from levy.agents.levy_v0 import FACT_SHEET_TY2025, LevyV0, parse_fields
from levy.core.models import TaxpayerCase
from levy.evals.scoring import aggregate, score_one
from levy.llm.client import LLM
from levy.rules.ty2025 import Return1040, compute

HERE = Path(__file__).parent
DATA = HERE.parents[1] / "evals" / "datasets" / "ashgrove51"
STATUS_WORDS = {"single": "single", "married_filing_jointly": "married filing jointly",
                "married_filing_separately": "married filing separately", "head_of_household": "head of household",
                "qualifying_surviving_spouse": "qualifying surviving spouse"}


def documents(c: dict) -> str:
    lines = [f"Organiser (tax year 2025), confirmed by the firm: filing status {STATUS_WORDS[c['filing_status']]}; "
             f"taxpayer age {c['primary_age']} at 31 December 2025"
             + (f"; spouse age {c['spouse_age']}" if c.get("spouse_age") else "") + "; neither is blind."]
    for w in c["w2s"]:
        lines.append(f"Form W-2 (2025), employer {w['employer']}: box 1 wages, tips, other compensation "
                     f"{float(w['wages']):,.2f}; box 2 federal income tax withheld {float(w['federal_withholding']):,.2f}.")
    for i in c["interest"]:
        lines.append(f"Form 1099-INT (2025), payer {i['payer']}: box 1 interest income {float(i['interest']):,.2f}.")
    for d in c["dividends"]:
        lines.append(f"Form 1099-DIV (2025), payer {d['payer']}: box 1a total ordinary dividends "
                     f"{float(d['ordinary_dividends']):,.2f}; box 1b qualified dividends {float(d['qualified_dividends']):,.2f}.")
    for d in c["dependents"]:
        lines.append(f"Dependent: {d['first_name']}, age {d['age_at_year_end']} at 31 December 2025, "
                     f"{'valid SSN' if d['has_valid_ssn'] else 'no valid SSN'}, lived with the taxpayer "
                     f"{d['months_lived_with_taxpayer']} months of 2025.")
    if not c["dependents"]:
        lines.append("No dependents.")
    return "\n".join(lines)


SYS_DOCS = ("You are Levy, a careful US federal tax preparer. Prepare the tax year 2025 Form 1040 from the documents. "
            "Use the law in effect for tax year 2025. Show brief working, then output ONE JSON object inside a "
            "```json fenced block with exactly these integer fields (whole dollars): " + ", ".join(Return1040.FIELDS)
            + ". refund and amount_owed: one of them must be 0.")
SYS_EXTRACT = ("You read tax documents and return the facts they state, for a rules engine that does all the "
               "arithmetic. Do not compute anything. Return ONE JSON object in a ```json block with keys: "
               "filing_status (one of single, married_filing_jointly, married_filing_separately, head_of_household, "
               "qualifying_surviving_spouse), primary_age, spouse_age (null if none), primary_blind, spouse_blind, "
               "w2s [{employer, wages, federal_withholding}], interest [{payer, interest}], "
               "dividends [{payer, ordinary_dividends, qualified_dividends}], "
               "dependents [{first_name, age_at_year_end, has_valid_ssn, months_lived_with_taxpayer}]. "
               "Amounts as strings exactly as printed, without commas.")


def extract(llm, c):
    t = llm.complete(SYS_EXTRACT, "Documents:\n" + documents(c)).text
    m = re.findall(r"```json\s*(\{.*?\})\s*```", t, re.S)
    data = json.loads(m[-1] if m else t[t.find("{"): t.rfind("}") + 1])
    data.update(case_id=c["case_id"], tax_year=2025)
    for k in ("w2s", "interest", "dividends", "dependents"):
        data.setdefault(k, [])
    return data


def run_case(rec, llm, v0, v0fs):
    c, gold = rec["input"], rec["gold"]
    out = {}
    d = v0.draft(c)
    out["v0_json"] = d.fields
    for name, sys_ in (("model_computes", SYS_DOCS), ("model_factsheet", SYS_DOCS + "\n\n" + FACT_SHEET_TY2025)):
        try:
            out[name] = parse_fields(llm.complete(sys_, "Documents:\n" + documents(c)).text)
        except Exception:
            out[name] = None
    try:
        facts = extract(llm, c)
        out["model_extracts"] = compute(TaxpayerCase.from_dict(facts)).as_fields()
        out["_facts_ok"] = TaxpayerCase.from_dict(facts).to_dict() == TaxpayerCase.from_dict(c).to_dict()
    except Exception as e:
        out["model_extracts"] = None
        out["_error"] = f"{type(e).__name__}: {e}"
    out["code"] = compute(TaxpayerCase.from_dict(c)).as_fields()
    return dict(case_id=c["case_id"], segment=rec["segment"], gold=gold, pred=out,
                scores={k: score_one(v, gold) for k, v in out.items() if not k.startswith("_")})


def main():
    recs = [json.loads(p.read_text()) for p in sorted(DATA.glob("AG-*.json"))]
    llm = LLM(backend=os.environ.get("LEVY_BACKEND", "xai"), temperature=0.0, max_tokens=2000)
    v0 = LevyV0(llm)
    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(lambda r: run_case(r, llm, v0, None), recs))
    conds = ["v0_json", "model_computes", "model_factsheet", "model_extracts", "code"]
    summary = {k: aggregate([r["scores"][k] for r in rows]) for k in conds}
    wrong = {k: Counter(f for r in rows for f in r["scores"][k]["wrong"]).most_common(6) for k in conds}
    extract_errors = [dict(case=r["case_id"], err=r["pred"].get("_error"), wrong=r["scores"]["model_extracts"]["wrong"])
                      for r in rows if r["scores"]["model_extracts"]["wrong"]]
    (HERE / "ashgrove51_results.json").write_text(json.dumps(dict(
        model=llm.model, summary=summary, wrong_fields=wrong, extract_errors=extract_errors, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))
    print(json.dumps(wrong, indent=1))
    print(extract_errors)


if __name__ == "__main__":
    main()
