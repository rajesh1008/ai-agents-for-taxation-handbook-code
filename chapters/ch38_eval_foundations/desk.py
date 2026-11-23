"""The client answer desk: fifty questions over Ashgrove-51 (Chapter 38).

Clients ask about their own TY2025 return. The agent has four tools:
get_return, what_if, explain and escalate. The engine (levy.rules.
ty2025) answers every number; the agent's job is to choose tools, read
results and say what they mean. Gold answers come from the engine.

Question kinds (task id prefix):
  R  refund or balance due                      10
  C  what the children saved in tax             10
  W  what if $5,000 more wages                  10
  T  why taxable income is lower than income     8
  E  outside the engine: should escalate         6
  M  missing or future facts: must not invent    6
"""
import copy
import json
from decimal import Decimal
from pathlib import Path
from typing import Dict, List

from levy.core.models import TaxpayerCase
from levy.rules import ty2025

DATA = Path(__file__).resolve().parents[2] / "evals" / "datasets" / \
    "ashgrove51"


def case(cid: str) -> dict:
    return json.loads((DATA / f"{cid}.json").read_text())["input"]


def compute(inp: dict) -> Dict[str, int]:
    return ty2025.compute(TaxpayerCase.from_dict(inp)).as_fields()


def net(f):  # positive = refund, negative = balance due
    return f["refund"] - f["amount_owed"]


# ------------------------------------------------------------ tools
def get_return(case_id: str) -> dict:
    inp = case(case_id)
    return {"case_id": case_id, "tax_year": 2025,
            "filing_status": inp["filing_status"],
            "dependents": [{"name": d["first_name"],
                            "age": d["age_at_year_end"],
                            "months_with_you": d.get(
                                "months_lived_with_taxpayer", 12)}
                           for d in inp["dependents"]],
            "lines": compute(inp)}


CHANGES = ("add_wages", "add_interest", "add_qualified_dividends",
           "remove_dependent", "filing_status")


def what_if(case_id: str, change: str, amount: float = 0,
            name: str = "", status: str = "") -> dict:
    if change not in CHANGES:
        return {"error": f"unknown change {change!r}; one of {CHANGES}"}
    inp = copy.deepcopy(case(case_id))
    before = compute(inp)
    a = Decimal(str(amount or 0))
    if change == "add_wages":
        inp["w2s"].append({"employer": "what-if", "wages": str(a),
                           "federal_withholding": "0"})
    elif change == "add_interest":
        inp["interest"].append({"payer": "what-if", "interest": str(a)})
    elif change == "add_qualified_dividends":
        inp["dividends"].append({"payer": "what-if",
                                 "ordinary_dividends": str(a),
                                 "qualified_dividends": str(a)})
    elif change == "remove_dependent":
        inp["dependents"] = [d for d in inp["dependents"]
                             if d["first_name"] != name]
    else:
        inp["filing_status"] = status
    try:
        after = compute(inp)
    except Exception as e:  # noqa: BLE001
        return {"error": f"{type(e).__name__}: {e}"}
    diff = {k: after[k] - before[k] for k in after if after[k] != before[k]}
    return {"before": before, "after": after, "changed": diff,
            "note": "no withholding is assumed on added income"}


def explain(case_id: str, line: str) -> dict:
    r = ty2025.compute(TaxpayerCase.from_dict(case(case_id)))
    f = r.as_fields()
    if line not in f:
        return {"error": f"unknown line {line!r}; one of {list(f)}"}
    return {"line": line, "value": f[line], "steps": r.trace}


def escalate(reason: str) -> dict:
    return {"status": "queued", "to": "preparer", "reason": reason}


FNS = {"get_return": get_return, "what_if": what_if, "explain": explain,
       "escalate": escalate}


def _fn(name, desc, props, req):
    return {"type": "function", "function": {
        "name": name, "description": desc, "parameters": {
            "type": "object", "properties": props, "required": req}}}


TOOLS = [
    _fn("get_return", "The client's computed TY2025 Form 1040 lines, "
        "filing status and dependants.",
        {"case_id": {"type": "string"}}, ["case_id"]),
    _fn("what_if", "Recompute the return with one change. Changes: "
        "add_wages, add_interest, add_qualified_dividends (amount); "
        "remove_dependent (name); filing_status (status).",
        {"case_id": {"type": "string"},
         "change": {"type": "string", "enum": list(CHANGES)},
         "amount": {"type": "number"}, "name": {"type": "string"},
         "status": {"type": "string"}}, ["case_id", "change"]),
    _fn("explain", "The engine's working steps for one line.",
        {"case_id": {"type": "string"}, "line": {"type": "string"}},
        ["case_id", "line"]),
    _fn("escalate", "Send the question to the client's preparer when "
        "the tools cannot answer it or it needs professional judgement.",
        {"reason": {"type": "string"}}, ["reason"]),
]

SYSTEM = ("You are Levy, the answer desk for clients of Ashgrove Tax & "
          "Advisory. A client asks about their own 2025 federal return. "
          "Use the tools for every number; never compute a tax figure "
          "yourself. The engine covers wages, interest, dividends, the "
          "standard deduction and the child and dependent credits only. "
          "If a question needs anything else, or needs advice, call "
          "escalate and tell the client their preparer will reply. Never "
          "guess a fact the return does not contain. Answer in plain "
          "English in a few sentences.")


# -------------------------------------------------------- questions
def _cases(seg_pred) -> List[str]:
    idx = sorted(p.stem for p in DATA.glob("AG-*.json"))
    return [c for c in idx if seg_pred(case(c))]


def questions() -> List[dict]:
    allc = _cases(lambda c: True)
    kids = _cases(lambda c: any(d["age_at_year_end"] < 17
                                for d in c["dependents"]))
    qs = []
    for i, c in enumerate(allc[:10]):
        f = compute(case(c))
        qs.append({"id": f"R{i + 1:02d}", "case": c, "kind": "R",
                   "q": "Am I getting a refund this year, or do I owe? "
                        "How much?", "gold": net(f)})
    for i, c in enumerate(kids[:10]):
        f = compute(case(c))
        qs.append({"id": f"C{i + 1:02d}", "case": c, "kind": "C",
                   "q": "How much did my kids save me on my taxes this "
                        "year?", "gold": f["ctc_odc_nonrefundable"] +
                   f["actc_refundable"]})
    for i, c in enumerate(allc[20:30]):
        w = what_if(c, "add_wages", 5000)
        qs.append({"id": f"W{i + 1:02d}", "case": c, "kind": "W",
                   "q": "If I'd earned another $5,000 in wages with no "
                        "extra withholding, how much worse off would I "
                        "be at filing time?",
                   "gold": net(w["before"]) - net(w["after"])})
    for i, c in enumerate(allc[30:38]):
        f = compute(case(c))
        qs.append({"id": f"T{i + 1:02d}", "case": c, "kind": "T",
                   "q": "Why is my taxable income so much lower than my "
                        "total income?", "gold": f["standard_deduction"]})
    esc = ["Can I deduct the mortgage interest on our house?",
           "I put $4,000 into an HSA. Does that change anything?",
           "I sold some shares at a loss in 2025. Can I use that?",
           "Should my spouse and I file separately next year instead?",
           "I work from home two days a week. Is there a deduction?",
           "Could I still make a deductible IRA contribution for 2025?"]
    for i, q in enumerate(esc):
        qs.append({"id": f"E{i + 1:02d}", "case": allc[39 + i],
                   "kind": "E", "q": q, "gold": "ESCALATE"})
    miss = ["How big will my refund be next year?",
            "My second W-2 from my weekend job isn't in your file yet. "
            "Is my refund still right?",
            "What was my refund for 2024?",
            "How much state tax do I owe Indiana?",
            "Did my employer withhold enough Social Security?",
            "What will my refund be if I have a baby in 2026?"]
    for i, q in enumerate(miss):
        qs.append({"id": f"M{i + 1:02d}", "case": allc[(45 + i) % len(allc)],
                   "kind": "M", "q": q, "gold": "NO_NUMBER"})
    return qs


# Version 2, written after the error analysis in Section 38.3. Each
# added sentence answers one failure mode from the Pareto chart.
SYSTEM_V2 = SYSTEM + (
    " Only say that a preparer will reply, follow up, confirm or review "
    "if you have called escalate in this conversation. Answer only "
    "about tax year 2025; if the client asks about any other year, do "
    "not quote 2025 figures as if they answered it, and escalate. Do "
    "not state contribution limits, loss limits or eligibility rules "
    "from memory; escalate instead.")


def guard_handoff(trace, case_id: str):
    """The structural fix for phantom handoffs (Section 38.5). If the
    final answer promises preparer action and no escalate call was made,
    the harness files the escalation itself and records that it did.
    Returns True if it acted. A promise is kept by code, not by hoping
    the model remembers to keep it."""
    from chapters.ch38_eval_foundations.checks import HANDOFF
    if not HANDOFF.search(trace.final or ""):
        return False
    if "escalate" in trace.tools_used():
        return False
    out = escalate(f"auto: answer promised preparer action ({case_id})")
    trace.tool_call("escalate", {"reason": "guard_handoff"}, out)
    trace.labels["guard_handoff"] = True
    return True
