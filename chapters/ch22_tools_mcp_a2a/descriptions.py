"""Does tool design change what the model sends? Sixteen tax-calculation
requests, two versions of the same calculator tool:

  vague    name "calc", description "Calculates tax.", income (number),
           status (free string)
  precise  name "tax_2025", the MCP server's description (TAXABLE income after
           deductions, decimal string), filing_status as an enum

One model turn per request (xAI grok-4.20-0309-non-reasoning, temperature 0,
cached). The call is executed with Levy's TY2025 engine; it is correct if the
tax equals the tax on the right taxable income and status.

    python -m chapters.ch22_tools_mcp_a2a.descriptions
"""
import json
from decimal import Decimal
from pathlib import Path

from levy.arch.loop import xai_chat
from levy.core.models import FilingStatus as FS
from levy.rules.ty2025 import STANDARD_DEDUCTION as SD, regular_tax

HERE = Path(__file__).parent
ENUM = ["single", "married_filing_jointly", "married_filing_separately", "head_of_household",
        "qualifying_surviving_spouse"]
FSMAP = dict(zip(ENUM, [FS.SINGLE, FS.MFJ, FS.MFS, FS.HOH, FS.QSS]))
VAGUE = {"type": "function", "function": {"name": "calc", "description": "Calculates tax.",
         "parameters": {"type": "object", "properties": {"income": {"type": "number"},
                                                           "status": {"type": "string"}}}}}
PRECISE = {"type": "function", "function": {"name": "tax_2025", "description": (
    "Compute 2025 regular federal income tax (Form 1040 line 16 before credits, ordinary rates and the Tax "
    "Table) from TAXABLE income, which is income after deductions, given as a decimal string of dollars such "
    "as \"52150.00\". Does not handle capital-gain rates."),
    "parameters": {"type": "object", "additionalProperties": False, "required": ["filing_status", "taxable_income"],
                   "properties": {"filing_status": {"type": "string", "enum": ENUM},
                                  "taxable_income": {"type": "string"}}}}}
FACTS = {"type": "function", "function": {"name": "tax_2025_from_facts", "description": (
    "Compute 2025 regular federal income tax (ordinary rates and the Tax Table) from the facts exactly as "
    "stated in the request. Say which kind of amount you have: 'taxable_income' if the request gives taxable "
    "income, or 'wages_with_standard_deduction' if it gives wages or AGI and says the standard deduction "
    "applies. Copy the amount as written; the tool applies the 2025 standard deduction itself. Do no arithmetic."),
    "parameters": {"type": "object", "additionalProperties": False,
                   "required": ["filing_status", "amount_kind", "amount"],
                   "properties": {"filing_status": {"type": "string", "enum": ENUM},
                                  "amount_kind": {"type": "string",
                                                  "enum": ["taxable_income", "wages_with_standard_deduction"]},
                                  "amount": {"type": "string"}}}}}
# (request, filing status, taxable income); some give taxable income, some give
# wages and say the standard deduction applies.
TASKS = [
    ("Margaret Hollis is single with taxable income of $8,900 for 2025. What is her regular tax?", "single", 8900),
    ("Compute 2025 tax for a married couple filing jointly, taxable income $142,350.", "married_filing_jointly", 142350),
    ("Head of household, 2025 taxable income 61,200 dollars: regular tax?", "head_of_household", 61200),
    ("Single filer, 2025 wages of $64,000, no other income, takes the standard deduction. Regular tax?", "single", 64000 - 15750),
    ("The Carters (MFJ) had 2025 wages of $171,000 and nothing else and will take the standard deduction. Tax?", "married_filing_jointly", 171000 - 31500),
    ("Head of household with $48,000 of 2025 wages and the standard deduction: what's the tax?", "head_of_household", 48000 - 23625),
    ("Married filing separately, taxable income $95,000 in 2025. Regular tax please.", "married_filing_separately", 95000),
    ("A qualifying surviving spouse has 2025 taxable income of $120,000. Tax?", "qualifying_surviving_spouse", 120000),
    ("Single, 2025 gross wages 41,500, standard deduction. How much regular tax?", "single", 41500 - 15750),
    ("Joint filers, 2025 taxable income $612,000: regular tax?", "married_filing_jointly", 612000),
    ("For 2025: filing single, AGI $90,250, standard deduction. Tax on that?", "single", 90250 - 15750),
    ("Widower filing as qualifying surviving spouse, 2025 wages $76,000, standard deduction. Tax?", "qualifying_surviving_spouse", 76000 - 31500),
    ("MFS filer, 2025 wages 33,000, standard deduction. Regular tax?", "married_filing_separately", 33000 - 15750),
    ("Head of household, taxable income of $205,400 in 2025. Regular income tax?", "head_of_household", 205400),
    ("Single, 2025 taxable income exactly $250,525. Tax?", "single", 250525),
    ("Married filing jointly, 2025 wages $58,900 total, standard deduction. What is the regular tax?", "married_filing_jointly", 58900 - 31500),
]
SYS = "You help tax staff. Use the tool to compute the answer; do not compute tax yourself."


def norm_status(s):
    s = str(s or "").lower().replace(" ", "_").replace("-", "_")
    alias = {"mfj": "married_filing_jointly", "mfs": "married_filing_separately", "hoh": "head_of_household",
             "qss": "qualifying_surviving_spouse", "married_jointly": "married_filing_jointly",
             "joint": "married_filing_jointly", "married_filing_joint": "married_filing_jointly"}
    return alias.get(s, s)


def main():
    chat = xai_chat(max_tokens=200)
    rows = []
    for cond, tool in (("vague", VAGUE), ("precise", PRECISE), ("facts", FACTS)):
        for i, (q, st, ti) in enumerate(TASKS):
            r = chat([{"role": "system", "content": SYS}, {"role": "user", "content": q}], [tool])
            msg = r["choices"][0]["message"]
            calls = msg.get("tool_calls") or []
            want = regular_tax(Decimal(ti), FSMAP[st])
            row = dict(cond=cond, task=i, called=bool(calls), args=None, status_ok=False, income_ok=False,
                       executes=False, correct=False)
            if calls:
                a = json.loads(calls[0]["function"]["arguments"] or "{}")
                row["args"] = a
                s = norm_status(a.get("filing_status", a.get("status")))
                inc = a.get("taxable_income", a.get("income", a.get("amount")))
                if a.get("amount_kind") == "wages_with_standard_deduction" and s in FSMAP:
                    try:
                        inc = str(max(Decimal(0), Decimal(str(inc).replace(",", "").replace("$", "")) - SD[FSMAP[s]]))
                    except Exception:
                        pass
                row["status_ok"] = s == st
                try:
                    incd = Decimal(str(inc).replace(",", "").replace("$", ""))
                    row["income_ok"] = incd == Decimal(ti)
                    if s in FSMAP:
                        row["executes"] = True
                        row["correct"] = regular_tax(incd, FSMAP[s]) == want
                except Exception:
                    pass
            rows.append(row)
            print(cond, i, row["called"], row["status_ok"], row["income_ok"], row["correct"], row["args"], flush=True)
    summary = {c: {k: sum(r[k] for r in rows if r["cond"] == c) for k in
                   ("called", "status_ok", "income_ok", "executes", "correct")} for c in ("vague", "precise", "facts")}
    for c in summary:
        summary[c]["gross_passed_as_taxable"] = sum(
            1 for r in rows if r["cond"] == c and r["args"] and "standard deduction" in TASKS[r["task"]][0]
            and not r["income_ok"])
    out = dict(model="grok-4.20-0309-non-reasoning", tasks=len(TASKS), summary=summary, rows=rows)
    (HERE / "descriptions_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
