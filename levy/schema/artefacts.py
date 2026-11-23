"""JSON Schemas for Levy's artefacts (Chapter 37).

Each schema is written to the subset xAI's structured outputs enforce
(sources/xai_structured_outputs_extract.txt): types, enums, patterns
without lookaround or flags, nullable fields as type arrays, and
additionalProperties false. Rules that need if/then, or that compare
two fields, live in levy.schema.rules, because the decoder treats
those keywords as best-effort.

HOUSEHOLD       intake facts; every fact the note may omit is nullable
HOUSEHOLD_REQ   the same with SSNs required and non-null: the schema a
                hurried engineer writes, kept to measure what it does
RESEARCH_DRAFT  Chapter 36's draft, answer plus cited claims
HOUSEHOLD_V2    after Experiment 1: null added to the status enum, and
                the status carries the note's own words as evidence
ARITH_ANSWER_FIRST / ARITH_WORK_FIRST   Chapter 35's question, two key
                orders
"""
import copy

SSN_PATTERN = r"\d{3}-\d{2}-\d{4}"
RELATIONSHIPS = ["son", "daughter", "stepchild", "foster child",
                 "sibling", "parent", "grandchild", "other"]


def _nullable(schema: dict) -> dict:
    s = copy.deepcopy(schema)
    t = s.get("type")
    s["type"] = [t, "null"] if isinstance(t, str) else t
    return s


_PERSON = {"type": "object", "additionalProperties": False,
           "properties": {"name": {"type": "string", "minLength": 1},
                          "ssn": _nullable({"type": "string",
                                            "pattern": SSN_PATTERN})},
           "required": ["name", "ssn"]}
_DEP = {"type": "object", "additionalProperties": False,
        "properties": {
            "name": {"type": "string", "minLength": 1},
            "ssn": _nullable({"type": "string", "pattern": SSN_PATTERN}),
            "relationship": {"type": "string", "enum": RELATIONSHIPS},
            "months_in_home": _nullable({"type": "integer", "minimum": 0,
                                         "maximum": 12})},
        "required": ["name", "ssn", "relationship", "months_in_home"]}

HOUSEHOLD = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "filing_status": _nullable({"type": "string", "enum": [
            "single", "mfj", "mfs", "hoh", "qss"]}),
        "primary": _PERSON,
        "spouse": _nullable(_PERSON),
        "dependents": {"type": "array", "items": _DEP, "maxItems": 10},
        "wages": _nullable({"type": "string",
                            "pattern": r"\d+\.\d{2}"}),
        "missing": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["filing_status", "primary", "spouse", "dependents",
                 "wages", "missing"],
}


def _require_ssns(s: dict) -> dict:
    s = copy.deepcopy(s)
    for obj in (s["properties"]["primary"],
                s["properties"]["dependents"]["items"]):
        obj["properties"]["ssn"] = {"type": "string",
                                    "pattern": SSN_PATTERN}
    sp = s["properties"]["spouse"]
    sp["properties"]["ssn"] = {"type": "string", "pattern": SSN_PATTERN}
    return s


HOUSEHOLD_REQ = _require_ssns(HOUSEHOLD)



def _with_null_enum(s: dict) -> dict:
    s = _nullable(s)
    s["enum"] = list(s["enum"]) + [None]
    return s


HOUSEHOLD_V2 = copy.deepcopy(HOUSEHOLD)
HOUSEHOLD_V2["properties"]["filing_status"] = _with_null_enum(
    {"type": "string", "enum": ["single", "mfj", "mfs", "hoh", "qss"]})
HOUSEHOLD_V2["properties"]["status_evidence"] = {
    "type": ["string", "null"],
    "description": "the note's exact words that state the filing "
                   "status, copied verbatim; null if the note does "
                   "not state one"}
HOUSEHOLD_V2["required"] = HOUSEHOLD["required"] + ["status_evidence"]

RESEARCH_DRAFT = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "answer": {"type": "string", "minLength": 1},
        "claims": {"type": "array", "maxItems": 8, "items": {
            "type": "object", "additionalProperties": False,
            "properties": {"sentence": {"type": "string", "minLength": 1},
                           "cite": {"type": "string", "minLength": 1},
                           "quote": {"type": "string"}},
            "required": ["sentence", "cite", "quote"]}},
    },
    "required": ["answer", "claims"],
}

_TAX = {"type": "string", "pattern": r"\d+"}
_WORK = {"type": "string", "minLength": 1}
ARITH_ANSWER_FIRST = {
    "type": "object", "additionalProperties": False,
    "properties": {"tax": _TAX, "working": _WORK},
    "required": ["tax", "working"]}
ARITH_WORK_FIRST = {
    "type": "object", "additionalProperties": False,
    "properties": {"working": _WORK, "tax": _TAX},
    "required": ["working", "tax"]}


def response_format(name: str, schema: dict) -> dict:
    """The xAI / OpenAI-compatible request field for strict output."""
    return {"type": "json_schema",
            "json_schema": {"name": name, "schema": schema,
                            "strict": True}}
