"""Experiment 6: does prompt order decide the provider's cache hits?
(Chapter 56)

The same 24 W-2 extractions, sent twice with identical content in two
orders:
  stable first   system message = reference notes + instructions,
                 user message = the document
  variable first system message = the document, then the reference
                 notes and instructions; user message = a fixed line
The reference notes (box definitions from docs.py, repeated as a
preparer's crib sheet would be) make the stable part long enough to
cache. grok-4.20-0309-non-reasoning, temperature 0, strict schema.
The provider's cached_tokens and cost are recorded for every call.
Cached; rerun replays. Writes cache_results.json.
Run: python3 -m chapters.ch56_economics.cache_exp
"""
import json
from pathlib import Path

from chapters.ch56_economics.docs import FIELDS, build
from chapters.ch56_economics.extract import (SYSTEM, correct, read_json,
                                             schema)
from levy.llm.client import LLM

HERE = Path(__file__).parent
G420 = "grok-4.20-0309-non-reasoning"


def reference():
    lines = ["Reference notes for reading Form W-2, 1099-INT and 1099-DIV."]
    for kind, fields in FIELDS.items():
        for key, label in fields:
            lines.append(f"{kind} {label}: return as '{key}'. Amounts may "
                         "use commas, spaces or nothing as the thousands "
                         "separator; two decimals are cents. Ignore payer "
                         "addresses, OMB numbers, copy labels and VOID or "
                         "CORRECTED marks unless the box itself is marked.")
    lines.append("Box 3 social security wages cannot exceed the wage base "
                 "for the year. Box 5 Medicare wages are normally at least "
                 "box 3. Qualified dividends cannot exceed ordinary "
                 "dividends. Withholding is never more than the income.")
    return "\n".join(lines * 3)


def main():
    docs = [d for d in build() if d["kind"] == "W-2"]
    ref = reference()
    llm = LLM(backend="xai", model=G420, temperature=0.0, max_tokens=200,
              response_format=schema("W-2"))
    keys = ", ".join(k for k, _ in FIELDS["W-2"])
    out = {}
    for cond in ("stable_first", "variable_first"):
        rows = []
        for d in docs:
            body = f"Document type: W-2\nReturn these keys: {keys}\n\n"
            if cond == "stable_first":
                r = llm.complete(SYSTEM + "\n\n" + ref, body + d["text"])
            else:
                r = llm.complete(d["text"] + "\n\n" + SYSTEM + "\n\n" + ref,
                                 body + "Read the document above.")
            rows.append({"prompt": r.input_tokens, "cached": r.cached_tokens,
                         "usd": r.cost_usd,
                         "right": correct(d, read_json(r.text))})
        out[cond] = {
            "calls": len(rows), "prompt": sum(x["prompt"] for x in rows),
            "cached": sum(x["cached"] for x in rows),
            "usd": sum(x["usd"] or 0 for x in rows),
            "right": sum(x["right"] for x in rows),
            "calls_with_cache_hit": sum(x["cached"] > 0 for x in rows),
            "per_call_cached": [x["cached"] for x in rows]}
    (HERE / "cache_results.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, {a: b for a, b in v.items() if a != "per_call_cached"})
        print(v["per_call_cached"])


if __name__ == "__main__":
    main()
