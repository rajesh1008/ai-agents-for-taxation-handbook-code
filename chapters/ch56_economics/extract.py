"""The parser, the model step and the independent check (Chapter 56)."""
import json
import re

from chapters.ch56_economics.docs import FIELDS, SS_BASE

LINE = re.compile(r"^(Box \S+ [^:]+): ([\d,]+\.\d\d)$")
SYSTEM = ("You extract box amounts from US tax information returns. "
          "Return JSON only. Use null for a box that is not on the "
          "document. Never compute or guess a missing box.")


def parse(doc_text):
    """Deterministic parser for the clean layout. None if not that
    layout."""
    first = doc_text.splitlines()[0]
    m = re.match(r"^Form (\S+)\s+Tax year (\d{4})$", first)
    if not m:
        return None
    kind = m.group(1)
    labels = {label: k for k, label in FIELDS.get(kind, [])}
    out = {k: None for k, _ in FIELDS.get(kind, [])}
    for ln in doc_text.splitlines()[2:]:
        mm = LINE.match(ln)
        if mm and mm.group(1) in labels:
            out[labels[mm.group(1)]] = float(mm.group(2).replace(",", ""))
    return out


def schema(kind):
    props = {k: {"type": ["number", "null"]} for k, _ in FIELDS[kind]}
    return {"type": "json_schema", "json_schema": {
        "name": kind.replace("-", "_").lower(), "strict": True,
        "schema": {"type": "object", "properties": props,
                   "required": list(props),
                   "additionalProperties": False}}}


def prompt(doc):
    return (f"Document type: {doc['kind']}\nReturn these keys: "
            + ", ".join(k for k, _ in FIELDS[doc["kind"]])
            + "\n\n" + doc["text"])


def read_json(text):
    try:
        return json.loads(text)
    except ValueError:
        return None


def check(kind, ans):
    """Independent of whoever produced ans: every box present and
    numeric, and the boxes consistent with each other."""
    if not isinstance(ans, dict):
        return False
    vals = [ans.get(k) for k, _ in FIELDS[kind]]
    if any(not isinstance(v, (int, float)) or v < 0 for v in vals):
        return False
    if kind == "W-2":
        return (ans["fed_wh"] < ans["wages"]
                and ans["ss_wages"] <= SS_BASE
                and ans["medicare_wages"] >= ans["ss_wages"])
    if kind == "1099-DIV":
        return ans["qualified_div"] <= ans["ordinary_div"]
    return ans["int_fed_wh"] <= ans["interest"]


def correct(doc, ans):
    if not isinstance(ans, dict):
        return False
    for k, _ in FIELDS[doc["kind"]]:
        want = doc["truth"].get(k)
        got = ans.get(k)
        if want is None:
            if got is not None:
                return False
        elif not isinstance(got, (int, float)) or abs(got - want) > .005:
            return False
    return True
