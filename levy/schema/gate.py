"""The fail-closed gate every structured artefact passes (Chapter 37).

    decide(text, schema, rules, evidence=None) -> Verdict

Order: parse, schema, business rules, evidence. Outcomes:

PASS       nothing found; the artefact may go on
REPAIR     the model's mapping is wrong (parse or schema errors, or an
           ERROR the model introduced); one more model round may fix it
ASK        a fact is missing or the client's own data is wrong
           (NEEDS_FACT, or an ERROR the source itself carries); only a
           person can fix it, and no repair is attempted
STOP       anything the gate cannot classify: a crashing rule, a
           validator that will not load, an unknown finding kind

Nothing but PASS lets an artefact through. A gate that errors returns
STOP; it never returns PASS by default.
"""
import json
import re
from decimal import Decimal, InvalidOperation
from dataclasses import dataclass, field
from typing import Callable, List, Optional

from jsonschema import Draft7Validator

from levy.schema.rules import ERROR, NEEDS_FACT, Finding, Rule, run

PASS, REPAIR, ASK, STOP = "PASS", "REPAIR", "ASK", "STOP"
STATUS_WORDS = {"single": r"\bsingle\b",
                "mfj": r"\bjoint(ly)?\b",
                "mfs": r"\bseparate(ly)?\b",
                "hoh": r"\bhead of household\b",
                "qss": r"\bsurviving spouse\b|\bwidow"}


@dataclass
class Verdict:
    outcome: str
    obj: Optional[dict] = None
    reasons: List[str] = field(default_factory=list)
    findings: List[Finding] = field(default_factory=list)


def evidence_check(note: str, obj: dict) -> List[Finding]:
    """The status must be stated in the note, in the note's words."""
    st, ev = obj.get("filing_status"), obj.get("status_evidence")
    if st is None:
        return []
    if not ev or ev not in note:
        return [Finding("L-EVIDENCE", ERROR, "status_evidence",
                        "status evidence is not a quote from the note")]
    if not re.search(STATUS_WORDS[st], ev, re.I):
        return [Finding("L-EVIDENCE", ERROR, "filing_status",
                        f"evidence {ev!r} does not state {st}")]
    return []


def decide(text: str, schema: dict, rules: List[Rule],
           note: Optional[str] = None,
           source_errors: Callable[[Finding], bool] = lambda f: False
           ) -> Verdict:
    try:
        obj = json.loads(text)
    except (json.JSONDecodeError, TypeError) as e:
        return Verdict(REPAIR, None, [f"parse: {e}"])
    if not isinstance(obj, dict):
        return Verdict(REPAIR, None, ["parse: not an object"])
    try:
        errs = [e.message for e in Draft7Validator(schema).iter_errors(obj)]
    except Exception as e:  # a broken schema stops everything
        return Verdict(STOP, obj, [f"schema unusable: {e}"])
    if errs:
        return Verdict(REPAIR, obj, ["schema: " + m for m in errs])
    found = run(rules, obj)
    if note is not None:
        source_errors = source_check(obj, note)
        if "status_evidence" in obj:
            found += evidence_check(note, obj)
    kinds = {f.kind for f in found}
    if kinds - {ERROR, NEEDS_FACT}:
        return Verdict(STOP, obj, ["unknown finding kind"], found)
    if any(f.message.startswith("rule raised") for f in found):
        return Verdict(STOP, obj, ["a rule crashed"], found)
    ask = [f for f in found if f.kind == NEEDS_FACT or
           (f.kind == ERROR and source_errors(f))]
    fix = [f for f in found if f.kind == ERROR and not source_errors(f)]
    if fix:
        return Verdict(REPAIR, obj, [f.rule for f in fix], found)
    if ask:
        return Verdict(ASK, obj, [f.rule for f in ask], found)
    return Verdict(PASS, obj, [], found)


def value_at(obj, path: str):
    cur = obj
    for part in [p for p in path.split("/") if p]:
        if isinstance(cur, list):
            cur = cur[int(part)] if part.isdigit() and \
                int(part) < len(cur) else None
        elif isinstance(cur, dict):
            cur = cur.get(part)
        else:
            return None
    return cur


def _num(x):
    try:
        return Decimal(str(x).replace(",", "")).normalize()
    except InvalidOperation:
        return None


def source_check(obj: dict, note: str) -> Callable[[Finding], bool]:
    """True when the value a finding flags is written in the note:
    identifiers compared without spaces and dashes, amounts compared
    as numbers (so 4590.0 matches "Rs 4,590")."""
    flat = re.sub(r"[\s-]", "", note)
    nums = {_num(t) for t in re.findall(r"\d[\d,]*(?:\.\d+)?", note)}

    def f(finding: Finding) -> bool:
        if finding.rule == "L-EVIDENCE":
            return False
        v = value_at(obj, finding.path)
        if v is None or isinstance(v, (dict, list)):
            return False
        if isinstance(v, (int, float)) or _num(v) is not None and \
                re.fullmatch(r"[\d.,]+", str(v)):
            return _num(v) in nums
        return re.sub(r"[\s-]", "", str(v)) in flat
    return f
