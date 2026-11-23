"""Experiment 1: the same 24 intake notes, three ways of asking.

- prompt:     the schema described in words, "reply with JSON only";
              no response_format. Parsed and validated afterwards.
- strict:     response_format with HOUSEHOLD (nullable facts).
- strict_req: response_format with HOUSEHOLD_REQ, where every SSN is
              required and non-null: the schema a hurried engineer
              writes. The decoder must produce an SSN for every person.

Every output is parsed, validated against HOUSEHOLD, scored against the
gold record and run through the US business rules (test environment).
One sample per note and mode at temperature 0.

    python -m chapters.ch37_schema_gates.intake_exp
"""
import json
from pathlib import Path

from jsonschema import Draft7Validator

from chapters.ch37_schema_gates.intake import NOTES, SYSTEM, score
from levy.llm.client import LLM
from levy.schema import artefacts as A
from levy.schema import rules as R

HERE = Path(__file__).resolve().parent
SHAPE = ('{"filing_status": "single|mfj|mfs|hoh|qss" or null, '
         '"primary": {"name": "...", "ssn": "123-00-4567" or null}, '
         '"spouse": {"name": "...", "ssn": ...} or null, '
         '"dependents": [{"name": "...", "ssn": ... or null, '
         '"relationship": "son|daughter|stepchild|foster child|sibling|'
         'parent|grandchild|other", "months_in_home": 0-12 or null}], '
         '"wages": "12345.67" or null, "missing": ["..."]}')
MODES = {"prompt": None, "strict": A.HOUSEHOLD,
         "strict_req": A.HOUSEHOLD_REQ}


def parse(text):
    """Strict parse: the whole reply must be one JSON object."""
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        return None, "not JSON"
    if not isinstance(obj, dict):
        return None, "not an object"
    return obj, None


def check(obj):
    v = Draft7Validator(A.HOUSEHOLD)
    errs = sorted("/".join(map(str, e.absolute_path)) + ": " + e.message
                  for e in v.iter_errors(obj))
    return errs


def run():
    rows, tok = [], {}
    for mode, schema in MODES.items():
        rf = None if schema is None else A.response_format(
            "household", schema)
        llm = LLM(backend="xai", temperature=0.0, max_tokens=900,
                  response_format=rf)
        tin = tout = 0
        for n in NOTES:
            p = n["note"]
            if schema is None:
                p += "\n\nReply with JSON only, in this shape: " + SHAPE
            r = llm.complete(SYSTEM, p)
            tin += r.input_tokens or 0
            tout += r.output_tokens or 0
            obj, perr = parse(r.text)
            errs = check(obj) if obj is not None else [perr]
            rows.append({
                "id": n["id"], "mode": mode, "text": r.text,
                "parse_error": perr, "schema_errors": errs,
                "score": score(obj, n["gold"]) if obj else None,
                "findings": [f.__dict__ for f in R.run(
                    R.us_rules("test"), obj)] if obj else None})
        tok[mode] = {"in": tin, "out": tout}
    out = {"model": "grok-4.20-0309-non-reasoning", "tokens": tok,
           "rows": rows}
    (HERE / "intake_results.json").write_text(json.dumps(out, indent=1,
                                                         default=str))
    return out


def summary(d=None):
    d = d or json.loads((HERE / "intake_results.json").read_text())
    s = {}
    for mode in MODES:
        rs = [r for r in d["rows"] if r["mode"] == mode]
        sc = [r["score"] for r in rs if r["score"]]
        s[mode] = {
            "parsed": sum(r["parse_error"] is None for r in rs),
            "valid": sum(not r["schema_errors"] for r in rs),
            "fields": sum(x["fields"] for x in sc),
            "right": sum(x["right"] for x in sc),
            "invented": sum(len(x["invented"]) for x in sc),
            "altered": sum(len(x["altered"]) for x in sc),
            "dropped": sum(len(x["dropped"]) for x in sc),
            "notes_with_invention": sorted(
                r["id"] for r in rs if r["score"]
                and r["score"]["invented"]),
        }
    return s


if __name__ == "__main__":
    run()
    print(json.dumps(summary(), indent=1))
