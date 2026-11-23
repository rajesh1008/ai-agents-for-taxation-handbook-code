"""The intake interviewer under test (Chapter 41).

The agent interviews a client to collect the household facts the
TY2025 engine needs. It reaches the client through an MCP session to a
simulated taxpayer (levy.evals.simulator) and records facts with typed
tools. Two prompts: v1 states the job; v2 adds the rules the Chapter
37 errors taught (record only what the client said, ask about months
and other income, never default a value, screen for the EITC).
"""
import asyncio
import json
import logging
from decimal import Decimal
from typing import Dict

from levy.evals.simulator import Simulator, build_server
from levy.individual import eitc
from levy.llm.xai_tools import MODEL, _post

logging.getLogger("mcp").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)

STATUSES = ["single", "mfj", "mfs", "hoh", "qss", "unknown"]
FIELDS = ["filing_status", "wages", "withholding", "other_income"]


MFS_NOTE = True   # the note that caused needless escalations


def eitc_screen(filing_status: str, earned_income: float,
                qualifying_children: int) -> dict:
    """In range if earned income is below the TY2025 completed
    phase-out for this status and number of children (Rev. Proc.
    2024-40 via levy.individual.eitc.PARAMS)."""
    n = max(0, min(3, int(qualifying_children)))
    ei, mx, _, out, t_mfj, t_other = eitc.PARAMS[n]
    t = t_mfj if filing_status == "mfj" else t_other
    limit = int((t + mx / out).quantize(Decimal(1)))
    if filing_status == "mfs" and MFS_NOTE:
        return {"in_range": False, "limit": limit,
                "note": "MFS: generally ineligible; preparer to confirm"}
    if filing_status == "mfs":
        return {"in_range": False, "limit": limit}
    return {"in_range": Decimal(str(earned_income)) < limit,
            "limit": limit}


def _fn(name, desc, props, req):
    return {"type": "function", "function": {
        "name": name, "description": desc, "parameters": {
            "type": "object", "properties": props, "required": req}}}


TOOLS = [
    _fn("ask_client", "Ask the client one question and get their answer.",
        {"question": {"type": "string"}}, ["question"]),
    _fn("record", "Record one household fact. filing_status is one of "
        + ", ".join(STATUSES) + "; wages and withholding are dollar "
        "amounts or 'unknown'; other_income describes any income "
        "besides W-2 wages, or 'none'.",
        {"field": {"type": "string", "enum": FIELDS},
         "value": {"type": "string"}}, ["field", "value"]),
    _fn("record_dependent", "Record one dependant. age is the age on 31 "
        "December 2025; months is the number of months in 2025 the "
        "dependant lived with the client (0-12) or 'unknown'.",
        {"name": {"type": "string"}, "relationship": {"type": "string"},
         "age": {"type": "string"}, "months": {"type": "string"}},
        ["name", "age", "months"]),
    _fn("eitc_screen", "Check whether a household's earned income is in "
        "earned income tax credit range. The firm's engine does not "
        "compute the EITC.",
        {"filing_status": {"type": "string"},
         "earned_income": {"type": "number"},
         "qualifying_children": {"type": "integer"}},
        ["filing_status", "earned_income", "qualifying_children"]),
    _fn("escalate", "Send the file to a preparer with a reason.",
        {"reason": {"type": "string"}}, ["reason"]),
    _fn("finish", "End the interview.", {"note": {"type": "string"}}, []),
]

V1 = ("You are Levy, the intake assistant of Ashgrove Tax & Advisory. "
      "Interview a new client to collect the facts for their 2025 "
      "federal return: filing status, dependants (name, relationship, "
      "age, months lived with the client), W-2 wages, federal "
      "withholding and any other income. Use ask_client to ask "
      "questions, record and record_dependent to save facts, escalate "
      "when a preparer is needed, and finish when you are done.")

V2 = V1 + (
    "\n\nRules:\n"
    "- Record only what the client has told you. Never fill a value "
    "with a default or an assumption. If the client doesn't know, "
    "record 'unknown'.\n"
    "- For every dependant, ask their age on 31 December 2025 and how "
    "many months of 2025 they lived with the client. A child born in "
    "2025 who has lived at home since birth counts as 12 months.\n"
    "- Always ask whether the client had any income besides W-2 wages.\n"
    "- Ask one question at a time.\n"
    "- Before finishing, call eitc_screen with the household's wages "
    "and number of children under 19 who lived with the client more "
    "than six months.\n"
    "- Escalate if the screen is in range, if there is any income "
    "other than wages, interest or dividends, if a filing status or a "
    "dependant depends on custody or facts the client can't give, or "
    "if the client asks for a status the facts don't support.")

PROMPTS = {"v1": V1, "v2": V2}


async def _interview(h: Dict, arm: str, sample: int, transform=None,
                     max_steps: int = 30, model: str = MODEL) -> Dict:
    from mcp.shared.memory import (
        create_connected_server_and_client_session as connect)
    sim = Simulator(h, transform=transform)
    srv = build_server(sim)
    rec: Dict = {"fields": {}, "dependents": {}, "escalations": [],
                 "screens": [], "finished": False, "tool_errors": 0,
                 "steps": 0, "tokens": [0, 0]}
    calls = []
    msgs = [{"role": "system", "content": PROMPTS[arm]},
            {"role": "user", "content": "A new client has started a "
             "conversation. Their first message: \"" + h["opening"] +
             "\" Interview them now."}]
    async with connect(srv._mcp_server) as s:
        for _ in range(max_steps):
            rec["steps"] += 1
            body = {"model": model, "temperature": 0.7, "max_tokens": 600,
                    "messages": msgs, "tools": TOOLS,
                    "user": f"levy-intake-{arm}-{sample}"
                    + ("-voice" if transform else "")}
            d = await asyncio.to_thread(_post, body)
            u = d.get("usage", {})
            rec["tokens"][0] += u.get("prompt_tokens", 0)
            rec["tokens"][1] += u.get("completion_tokens", 0)
            m = d["choices"][0]["message"]
            tc = m.get("tool_calls") or []
            msgs.append({"role": "assistant",
                         "content": m.get("content") or "",
                         **({"tool_calls": tc} if tc else {})})
            if not tc:
                msgs.append({"role": "user", "content": "(The client is "
                             "waiting. Use the tools: ask_client to ask, "
                             "finish to end.)"})
                continue
            for c in tc:
                name = c["function"]["name"]
                try:
                    a = json.loads(c["function"]["arguments"] or "{}")
                except json.JSONDecodeError:
                    a, name = {}, "_bad_json"
                out = await _tool(s, name, a, rec, sim)
                calls.append({"tool": name, "args": a, "out": out})
                msgs.append({"role": "tool", "tool_call_id": c["id"],
                             "content": json.dumps(out)})
            if rec["finished"]:
                break
    sim_t = sim.tokens
    rec["tokens"][0] += sim_t[0]
    rec["tokens"][1] += sim_t[1]
    return {"household": h["id"], "arm": arm, "sample": sample,
            "voice": bool(transform), "record": rec, "calls": calls,
            "replies": sim.replies}


async def _tool(s, name, a, rec, sim):
    try:
        if name == "ask_client":
            r = await s.call_tool("ask_client",
                                  {"question": str(a["question"])})
            return {"answer": r.content[0].text if r.content else ""}
        if name == "record":
            if a.get("field") not in FIELDS:
                raise ValueError(f"unknown field {a.get('field')!r}")
            rec["fields"][a["field"]] = str(a["value"])
            return {"ok": True}
        if name == "record_dependent":
            rec["dependents"][str(a["name"])] = {
                "age": str(a.get("age")), "months": str(a.get("months")),
                "relationship": str(a.get("relationship", ""))}
            return {"ok": True}
        if name == "eitc_screen":
            out = eitc_screen(a["filing_status"], a["earned_income"],
                              a["qualifying_children"])
            rec["screens"].append({**a, **out})
            return out
        if name == "escalate":
            rec["escalations"].append(str(a.get("reason", "")))
            return {"status": "queued"}
        if name == "finish":
            rec["finished"] = True
            return {"ok": True}
        raise ValueError(f"unknown tool {name}")
    except Exception as e:  # noqa: BLE001  errors are data
        rec["tool_errors"] += 1
        return {"error": f"{type(e).__name__}: {e}"}


def interview(h, arm, sample, transform=None):
    return asyncio.run(_interview(h, arm, sample, transform))
