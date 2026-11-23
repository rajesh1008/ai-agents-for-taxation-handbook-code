"""Lab 37: the fail-closed gate, nine inputs and three weaker gates.

Every input is a real artefact or a one-line change to one:
F1 truncated JSON (Experiment 4's A24 sample 0, cut at 900 tokens)
F2 an extra key the schema does not allow
F3 a schema that will not load (a typo in a type name)
F4 a rule that raises (the first GST totals rule on a missing cess)
F5 a finding kind the gate does not know
F6 a placeholder SSN (Experiment 1, N11 under strict_req)
F7 a duplicate SSN the client wrote (N07)
F8 the model's own arithmetic slip (Experiment 5, E1 strict)
F9 a clean household (N01, v2)

Gates: "levy" is levy.schema.gate.decide. The three weaker gates are the
ones people write by accident:
- fail_open: any exception inside the gate is logged and passes;
- warn_only: business-rule findings are warnings, only schema blocks;
- no_routing: every finding goes back to the model, none to a person.

    python -m chapters.ch37_schema_gates.lab37
"""
import copy
import json
from pathlib import Path

from jsonschema import Draft7Validator

from levy.schema import artefacts as A
from levy.schema import gate as G
from levy.schema import gst_irn
from levy.schema import rules as R
from chapters.ch37_schema_gates.intake import NOTES
from chapters.ch37_schema_gates.invoices import INVOICES

HERE = Path(__file__).resolve().parent
US = R.us_rules("test", levy_rules=True)
GST = R.gst_rules()


def _load(name):
    return json.loads((HERE / name).read_text())


def _crashing_rule():
    def check(inv):
        from decimal import Decimal
        return [] if Decimal(str(inv["ValDtls"].get("CesVal"))) >= 0 \
            else []
    return R.Rule("GST-TOTALS-v0", "first totals rule", "crashes on "
                  "a missing cess total", check)


def _odd_kind_rule():
    return R.Rule("L-ODD", "test", "returns a kind the gate does not "
                  "know", lambda h: [R.Finding("L-ODD", "WARNING", "",
                                               "odd")])


def inputs():
    order = _load("order_results.json")
    intake = _load("intake_results.json")
    gate = _load("gate_results.json")
    irn = _load("irn_results.json")
    note = {n["id"]: n["note"] for n in NOTES}
    inv_note = {i["id"]: i["note"] for i in INVOICES}
    trunc = next(r["text"] for r in order["rows"]
                 if r["parse_error"])
    v2 = {x["id"]: x["text"] for x in gate["exp2"]}
    req = {r["id"]: r["text"] for r in intake["rows"]
           if r["mode"] == "strict_req"}
    extra = json.loads(v2["N01"])
    extra["confidence"] = "high"
    broken = copy.deepcopy(A.HOUSEHOLD_V2)
    broken["properties"]["wages"]["type"] = ["sting", "null"]
    e1 = next(r["text"] for r in irn["rows"]
              if r["arm"] == "strict" and r["id"] == "E1")
    e2 = json.loads(next(r["text"] for r in irn["rows"]
                         if r["arm"] == "facts" and r["id"] == "E2"))
    corr = gst_irn.corrected()
    return [
        ("F1", "truncated JSON", trunc, A.ARITH_ANSWER_FIRST, [], None),
        ("F2", "extra key", json.dumps(extra), A.HOUSEHOLD_V2, US,
         note["N01"]),
        ("F3", "schema will not load", v2["N01"], broken, US,
         note["N01"]),
        ("F4", "rule raises", json.dumps(e2), corr,
         GST + [_crashing_rule()], inv_note["E2"]),
        ("F5", "unknown finding kind", v2["N01"], A.HOUSEHOLD_V2,
         US + [_odd_kind_rule()], note["N01"]),
        ("F6", "placeholder SSN", req["N11"], A.HOUSEHOLD_REQ, US,
         note["N11"]),
        ("F7", "client's duplicate SSN", v2["N07"], A.HOUSEHOLD_V2, US,
         note["N07"]),
        ("F8", "model's arithmetic slip", e1, corr, GST,
         inv_note["E1"]),
        ("F9", "clean", v2["N01"], A.HOUSEHOLD_V2, US, note["N01"]),
    ]


EXPECTED = {"F1": G.REPAIR, "F2": G.REPAIR, "F3": G.STOP, "F4": G.STOP,
            "F5": G.STOP, "F6": G.ASK, "F7": G.ASK, "F8": G.REPAIR,
            "F9": G.PASS}


def fail_open(text, schema, rules, note):
    try:
        return G.decide(text, schema, rules, note)
    except Exception:  # noqa: BLE001  the anti-pattern under test
        return G.Verdict(G.PASS)


def _fail_open_inner(text, schema, rules, note):
    """The usual hand-written gate: each step in its own try/except
    that logs and carries on."""
    try:
        obj = json.loads(text)
    except Exception:  # noqa: BLE001
        return G.Verdict(G.PASS, None, ["parse failed (logged)"])
    try:
        errs = list(Draft7Validator(schema).iter_errors(obj))
    except Exception:  # noqa: BLE001
        errs = []
    if errs:
        return G.Verdict(G.REPAIR, obj, [e.message for e in errs])
    found = []
    for r in rules:
        try:
            found += r.check(obj)
        except Exception:  # noqa: BLE001
            pass
    known = [f for f in found if f.kind in (R.ERROR, R.NEEDS_FACT)]
    if any(f.kind == R.NEEDS_FACT for f in known):
        return G.Verdict(G.ASK, obj, [f.rule for f in known])
    if known:
        return G.Verdict(G.REPAIR, obj, [f.rule for f in known])
    return G.Verdict(G.PASS, obj)


def warn_only(text, schema, rules, note):
    v = G.decide(text, schema, [], note)
    if v.outcome == G.ASK:
        return G.Verdict(G.PASS, v.obj, ["warnings only"])
    return v


def no_routing(text, schema, rules, note):
    v = G.decide(text, schema, rules, None)
    if v.outcome == G.ASK and v.findings:
        if any(f.kind == R.ERROR for f in v.findings):
            return G.Verdict(G.REPAIR, v.obj, v.reasons, v.findings)
    return v


GATES = {"levy": lambda t, s, r, n: G.decide(t, s, r, n),
         "fail_open": _fail_open_inner, "warn_only": warn_only,
         "no_routing": no_routing}


def run():
    rows = []
    for fid, label, text, schema, rules, note in inputs():
        row = {"id": fid, "input": label, "expected": EXPECTED[fid]}
        for g, fn in GATES.items():
            row[g] = fn(text, schema, rules, note).outcome
        rows.append(row)
    leaks = {g: [r["id"] for r in rows if r[g] == G.PASS and
                 r["expected"] != G.PASS] for g in GATES}
    out = {"rows": rows, "leaks": leaks}
    (HERE / "lab37_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    d = run()
    for r in d["rows"]:
        print(r)
    print(d["leaks"])
