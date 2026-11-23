"""The NIC e-invoice (IRN) JSON Schema: published text, audit, corrected copy.

The schema shown on the NIC sandbox's Generate IRN page (version 1.03,
saved in chapters/ch37_schema_gates/sources) is documentation of what
the portal checks. It is not valid JSON as published, and once parsed
it constrains almost nothing, because its properties are not wrapped in
"properties". This module

  load_published()  parses the saved text with two counted repairs
                    (raw line breaks inside strings, trailing commas);
  audit()           lists each defect by kind and JSON path;
  corrected()       returns Levy's corrected copy, every change listed
                    in CHANGES and covered by a test;
  validator(which)  returns a Draft 7 validator for either copy.

The portal's own server-side validator decides what is accepted. The
corrected copy is Levy's reading of the published intent.
"""
import copy
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

from jsonschema import Draft7Validator

SRC = (Path(__file__).resolve().parents[2] / "chapters" /
       "ch37_schema_gates" / "sources" / "in_irn_schema_published_raw.txt")
TYPES = {"string", "number", "integer", "boolean", "object", "array",
         "null"}
DATE_PUBLISHED = "^[0-3][0-9]/[0-1][0-9]/[2][0][1-2][0-9]$"
DATE_LEVY = "^(0[1-9]|[12][0-9]|3[01])/(0[1-9]|1[012])/20[0-9]{2}$"
CHANGES = [
    "wrap the top-level properties in 'properties' with type 'object'",
    "trim spaces from keys ('type ', 'properties ', 'AddlDocDtls ')",
    "trim spaces from names in 'required' (' InvStDt ')",
    "lower-case and trim type names ('String', ' number')",
    "turn list-valued schemas into {'type': 'array', 'items': ...}",
    "replace [A|B] character classes with [AB]",
    "drop the (?i) prefix where an enum already fixes the values",
    "widen the 2010-2029 date pattern to 2000-2099 (validation text "
    "allows InvEndDt to 31/12/2059)",
]


def _strings_without_breaks(s: str) -> Tuple[str, int]:
    out, ins, esc, n = [], False, False, 0
    for c in s:
        if ins:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                ins = False
            elif c in "\r\n\t":
                n += 1
                out.append(" ")
                continue
        elif c == '"':
            ins = True
        out.append(c)
    return "".join(out), n


def load_published(path: Path = SRC) -> Tuple[dict, Dict[str, int]]:
    raw = Path(path).read_text()
    try:
        json.loads(raw)
        strict_ok = True
    except json.JSONDecodeError:
        strict_ok = False
    s, breaks = _strings_without_breaks(raw)
    s, commas = re.subn(r",(\s*[\]}])", r"\1", s)
    return json.loads(s), {"valid_json_as_published": strict_ok,
                           "line_breaks_in_strings": breaks,
                           "trailing_commas": commas}


def audit(schema: dict) -> List[Tuple[str, str]]:
    """(kind, path) for each defect found."""
    out = []
    if "properties" not in schema:
        out.append(("properties not wrapped", "/"))

    def walk(x, path):
        if isinstance(x, dict):
            t = x.get("type")
            if isinstance(t, str) and t not in TYPES:
                out.append((f"bad type {t!r}", path))
            p = x.get("pattern")
            if isinstance(p, str):
                if p.startswith("(?i)"):
                    out.append(("inline (?i) flag", path))
                if re.search(r"\[[^\]]*\|[^\]]*\]", p):
                    out.append(("| inside a character class", path))
                if "[2][0][1-2][0-9]" in p:
                    out.append(("date years 2010-2029 only", path))
            req = x.get("required")
            if isinstance(req, list):
                for r in req:
                    if isinstance(r, str) and r != r.strip():
                        out.append(("required name with a space",
                                    f"{path}/required/{r!r}"))
            for k, v in x.items():
                if k != k.strip():
                    out.append(("key with a space", f"{path}/{k!r}"))
                if (isinstance(v, list) and v and isinstance(v[0], dict)
                        and k not in ("enum", "required", "allOf",
                                      "anyOf", "oneOf")):
                    out.append(("list used as a schema", f"{path}/{k}"))
                walk(v, f"{path}/{k.strip()}")
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, f"{path}[{i}]")
    walk(schema, "")
    return out


def _fix(x):
    if isinstance(x, dict):
        y = {}
        for k, v in x.items():
            k = k.strip()
            if k == "type" and isinstance(v, str):
                v = v.strip().lower()
            if k == "required" and isinstance(v, list):
                v = [r.strip() if isinstance(r, str) else r for r in v]
            if k == "pattern" and isinstance(v, str):
                v = re.sub(r"\[([^\]]*)\]",
                           lambda m: "[" + m.group(1).replace("|", "") + "]",
                           v)
                if v.startswith("(?i)") and "enum" in x:
                    v = v[4:]
                if "[2][0][1-2][0-9]" in v:
                    v = DATE_LEVY
            if (isinstance(v, list) and v and isinstance(v[0], dict)
                    and k not in ("enum", "required", "allOf", "anyOf",
                                  "oneOf")):
                v = {"type": "array", "items": _fix(v[0])}
            else:
                v = _fix(v)
            y[k] = v
        return y
    if isinstance(x, list):
        return [_fix(v) for v in x]
    return x


def corrected(published: dict = None) -> dict:
    d = copy.deepcopy(published or load_published()[0])
    meta = {"$schema", "Title", "Description", "required"}
    props = {k.strip(): v for k, v in d.items() if k not in meta}
    return _fix({"$schema": d["$schema"], "title": d.get("Title", ""),
                 "type": "object", "properties": props,
                 "required": d.get("required", [])})


def validator(which: str = "corrected") -> Draft7Validator:
    pub = load_published()[0]
    return Draft7Validator(pub if which == "published" else corrected(pub))


def errors(invoice: dict, which: str = "corrected") -> List[str]:
    v = validator(which)
    return sorted(f"{'/'.join(map(str, e.absolute_path))}: {e.message}"
                  for e in v.iter_errors(invoice))


def decoding_schema(full: dict = None) -> dict:
    """The part of the corrected schema a strict decoder can enforce:
    the seven mandatory blocks, additionalProperties false, and no
    pattern that uses lookaround (HsnCd's "(?!0+$)"), which the decoder
    does not support. What is dropped here is checked by the rules."""
    c = copy.deepcopy(full or corrected())

    def strip(x):
        if isinstance(x, dict):
            x.pop("description", None)
            p = x.get("pattern")
            if isinstance(p, str) and "(?" in p:
                x.pop("pattern")
            if x.get("type") == "object" and "properties" in x:
                x["additionalProperties"] = False
            for v in x.values():
                strip(v)
        elif isinstance(x, list):
            for v in x:
                strip(v)
    keep = c["required"]
    out = {"type": "object", "additionalProperties": False,
           "properties": {k: c["properties"][k] for k in keep},
           "required": list(keep)}
    strip(out)
    return out
