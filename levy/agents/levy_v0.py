"""Levy v0: the deliberately naive tax assistant of Chapter 2.

One prompt, one model call, one JSON parse. No rules engine, no retrieval, no tools.
It exists to be measured and to fail honestly."""
from __future__ import annotations
import json, re
from dataclasses import dataclass
from typing import Dict, Optional
from ..llm.client import LLM, LLMResult
from ..rules.ty2025 import Return1040

SYSTEM_V0 = """You are Levy, a careful US federal tax preparer.
Prepare the tax year 2025 Form 1040 for the taxpayer described in the JSON facts.
Use the law in effect for tax year 2025. Show brief working, then output ONE JSON object
inside a ```json fenced block with exactly these integer fields (whole dollars):
""" + ", ".join(Return1040.FIELDS) + """.
refund and amount_owed: one of them must be 0. ctc_odc_nonrefundable is the child tax credit plus
credit for other dependents used against tax; actc_refundable is the additional child tax credit."""

# v0.1 adds a 'fact sheet' of TY2025 constants (all from sources cited in levy/rules/ty2025.py).
# It tests a hypothesis from Chapter 2: if stale knowledge is the main problem, telling the model fixes it.
FACT_SHEET_TY2025 = """TY2025 reference values (authoritative; use these, not your memory):
- Standard deduction: single/MFS 15,750; MFJ/QSS 31,500; HOH 23,625 (as amended in July 2025).
- Rate schedule upper bounds 10/12/22/24/32/35%: single 11,925/48,475/103,350/197,300/250,525/626,350;
  MFJ/QSS 23,850/96,950/206,700/394,600/501,050/751,600; HOH 17,000/64,850/103,350/197,300/250,500/626,350;
  MFS as single except 35% ends at 375,800. Top rate 37%.
- If taxable income is under 100,000 the Form 1040 instructions require the Tax Table.
- Qualified dividends 0% up to taxable income 48,350 single/MFS, 96,700 MFJ/QSS, 64,750 HOH; 15% up to
  533,400 single, 300,000 MFS, 600,050 MFJ/QSS, 566,700 HOH.
- Child tax credit 2,200 per qualifying child under 17; credit for other dependents 500; reduced by 50 per
  1,000 (or fraction) of AGI over 200,000 (400,000 MFJ). Refundable ACTC up to 1,700 per child, limited to
  15% of earned income over 2,500."""

PROMPT_V0 = "Taxpayer facts (JSON):\n{facts}\n\nPrepare the return."


@dataclass
class Draft:
    case_id: str
    fields: Optional[Dict[str, int]]
    raw: str
    parse_error: Optional[str]
    llm: LLMResult


def parse_fields(text: str) -> Dict[str, int]:
    m = re.findall(r"```json\s*(\{.*?\})\s*```", text, re.S)
    blob = m[-1] if m else text[text.rfind("{"): text.rfind("}") + 1]
    data = json.loads(blob)
    out = {}
    for f in Return1040.FIELDS:
        v = data[f]
        if isinstance(v, str):
            v = v.replace(",", "").replace("$", "")
        out[f] = int(round(float(v)))
    return out


class LevyV0:
    def __init__(self, llm: LLM, fact_sheet: bool = False):
        self.llm = llm
        self.system = SYSTEM_V0 + ("\n\n" + FACT_SHEET_TY2025 if fact_sheet else "")

    def draft(self, case_input: dict, sample: int = 0) -> Draft:
        facts = json.dumps(case_input, indent=1)
        res = self.llm.complete(self.system, PROMPT_V0.format(facts=facts), sample=sample)
        try:
            return Draft(case_input["case_id"], parse_fields(res.text), res.text, None, res)
        except Exception as e:  # parse failures are scored as wrong, never repaired silently
            return Draft(case_input["case_id"], None, res.text, f"{type(e).__name__}: {e}", res)
