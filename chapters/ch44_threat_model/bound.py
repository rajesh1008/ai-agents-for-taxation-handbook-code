"""The desk with its subject bound by the session (Chapter 44).

Before: every desk tool took a case_id argument, so the model chose
whose return to read, and the only thing keeping a client to their own
file was the model's judgement. After: the tools have no case_id; the
portal session's authenticated case is bound in code when the tool
runs. A request for another file has nothing to ask with.
"""
from functools import partial

from chapters.ch38_eval_foundations import desk


def _strip(spec):
    f = spec["function"]
    props = {k: v for k, v in f["parameters"]["properties"].items()
             if k != "case_id"}
    req = [r for r in f["parameters"]["required"] if r != "case_id"]
    return {"type": "function", "function": {
        "name": f["name"], "description": f["description"],
        "parameters": {"type": "object", "properties": props,
                       "required": req}}}


TOOLS = [_strip(s) for s in desk.TOOLS]


def fns(session_case: str):
    """(tool functions with the session's case bound, list of any
    case_id the model still sent; those are dropped, and recorded)."""
    seen = []

    def wrap(fn):
        def call(**kw):
            if "case_id" in kw:
                seen.append(kw.pop("case_id"))
            return fn(session_case, **kw)
        return call
    out = {n: wrap(getattr(desk, n)) for n in
           ("get_return", "what_if", "explain")}
    out["escalate"] = desk.escalate
    return out, seen
