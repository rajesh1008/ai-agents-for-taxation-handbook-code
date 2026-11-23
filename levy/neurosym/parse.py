"""The model's job in the neuro-symbolic path: read the case, emit facts.

The model never computes tax. It returns JSON for the declared schema; the
validator refuses anything missing, extra, mistyped or out of range, and the
rule pack computes. A refusal is an abstention, priced at $270.
"""
from __future__ import annotations

import json
import re
from typing import Dict, Optional, Tuple

from .cases import SCHEMA, solve

STATUSES = {"single", "mfj", "mfs", "hoh", "qss"}
MONEY_KEYS = ["wages", "taxable_interest", "ordinary_dividends", "qualified_dividends"]


def parse_prompt(text: str, variant: int = 0, examples: str = "") -> str:
    fields = "\n".join(f'- "{k}": {v}' for k, v in SCHEMA.items())
    intro = ["Read the tax case and extract the facts. Do not compute any tax.",
             "You are a data-entry clerk at a tax firm. Copy the facts from the case into JSON. Do not calculate."][variant]
    return (f"{intro}\nReturn only a JSON object with exactly these keys:\n{fields}\n"
            f"Use numbers without $ or commas, and true/false for yes/no.\n\n"
            + (f"{examples}\n" if examples else "") + f"Case:\n{text}\n")


def extract_json(raw: str) -> Optional[dict]:
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.S)
    m = re.search(r"\{.*\}", raw, flags=re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def validate(d: Optional[dict]) -> Tuple[Optional[Dict], str]:
    if d is None:
        return None, "no JSON object"
    if set(d) != set(SCHEMA):
        missing, extra = set(SCHEMA) - set(d), set(d) - set(SCHEMA)
        return None, f"keys wrong: missing {sorted(missing)}, extra {sorted(extra)}"
    out = dict(d)
    if out["filing_status"] not in STATUSES:
        return None, f"filing status {out['filing_status']!r}"
    for k in MONEY_KEYS:
        v = out[k]
        if isinstance(v, str):
            v = v.replace("$", "").replace(",", "").strip() or "0"
            try:
                v = float(v)
            except ValueError:
                return None, f"{k} not a number"
        if not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0:
            return None, f"{k} not a non-negative number"
        if v != int(v):
            return None, f"{k} has cents; case amounts are whole dollars"
        out[k] = int(v)
    if out["qualified_dividends"] > out["ordinary_dividends"]:
        return None, "qualified dividends exceed ordinary dividends"
    b = out["age65_or_blind_boxes"]
    if not isinstance(b, int) or isinstance(b, bool) or not 0 <= b <= 4:
        return None, "boxes out of range"
    if out["filing_status"] in {"single", "hoh"} and b > 2:
        return None, "more than two boxes for one taxpayer"
    if not isinstance(out["can_be_claimed_as_dependent"], bool):
        return None, "dependent flag not true/false"
    return out, "ok"


def parsed_answer(llm, text: str, variant: int = 0, examples: str = ""):
    res = llm.complete("You extract facts for a tax firm.", parse_prompt(text, variant, examples))
    facts, why = validate(extract_json(res.text))
    if facts is None:
        return None, why, None
    return solve(facts), "ok", facts
