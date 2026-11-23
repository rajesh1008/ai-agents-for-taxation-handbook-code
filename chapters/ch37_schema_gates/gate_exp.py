"""Experiments 2 and 3: the v2 schema through the gate, then repair.

Exp 2: HOUSEHOLD_V2 (null allowed in the status enum, status evidence
quoted from the note), strict decoding, the gate with Levy's rules.

Exp 3: two repair policies on every non-PASS verdict from Exp 2 and
from Experiment 1's strict_req outputs, at most two model rounds:
- naive:  every finding goes back to the model as "fix these";
- routed: only REPAIR verdicts go back; ASK goes to a person.
The question is what the model does with a finding it cannot fix from
the note: a missing SSN or a duplicate the client wrote.

    python -m chapters.ch37_schema_gates.gate_exp
"""
import json
from pathlib import Path

from chapters.ch37_schema_gates.intake import NOTES, SYSTEM, score
from levy.llm.client import LLM
from levy.schema import artefacts as A
from levy.schema import gate as G
from levy.schema import rules as R

HERE = Path(__file__).resolve().parent
RULES = R.us_rules("test", levy_rules=True)
SYS_V2 = SYSTEM + (" Copy the note's exact words that state the filing "
                   "status into status_evidence; if the note states "
                   "none, use null for both.")


def _llm(schema):
    return LLM(backend="xai", temperature=0.0, max_tokens=900,
               response_format=A.response_format("household", schema))


def feedback(note, text, problems):
    return (note + "\n\nYour previous JSON was:\n" + text +
            "\n\nIt failed these checks:\n- " + "\n- ".join(problems) +
            "\n\nReply with corrected JSON.")


def problems(v):
    if v.findings:
        return [f"{f.rule} at {f.path}: {f.message}" for f in v.findings]
    return v.reasons


def repair(note, text, schema, system, policy, rounds=2):
    llm, trail = _llm(schema), []
    for k in range(rounds + 1):
        v = G.decide(text, schema, RULES, note)
        trail.append({"round": k, "outcome": v.outcome,
                      "reasons": v.reasons, "text": text})
        go = v.outcome not in (G.PASS, G.STOP)
        if policy == "routed":
            go = v.outcome == G.REPAIR
        if not go or k == rounds:
            return v, trail
        text = llm.complete(system, feedback(note, text, problems(v))).text
    return v, trail


def run():
    llm = _llm(A.HOUSEHOLD_V2)
    exp2 = []
    for n in NOTES:
        r = llm.complete(SYS_V2, n["note"])
        v = G.decide(r.text, A.HOUSEHOLD_V2, RULES, n["note"])
        exp2.append({"id": n["id"], "text": r.text,
                     "outcome": v.outcome, "reasons": v.reasons,
                     "score": score(v.obj, n["gold"]) if v.obj else None,
                     "tokens": [r.input_tokens, r.output_tokens]})
    e1 = json.loads((HERE / "intake_results.json").read_text())
    req = {r["id"]: r["text"] for r in e1["rows"]
           if r["mode"] == "strict_req"}
    exp3 = []
    for n in NOTES:
        v2 = [x for x in exp2 if x["id"] == n["id"]][0]["text"]
        starts = [("v2", v2, A.HOUSEHOLD_V2, SYS_V2),
                  ("req", req[n["id"]], A.HOUSEHOLD_REQ, SYSTEM)]
        for start, text, schema, system in starts:
            first = G.decide(text, schema, RULES, n["note"])
            if first.outcome == G.PASS:
                continue
            for policy in ("naive", "routed"):
                v, trail = repair(n["note"], text, schema, system, policy)
                exp3.append({"id": n["id"], "start": start,
                             "policy": policy, "first": first.outcome,
                             "final": v.outcome, "reasons": v.reasons,
                             "rounds": len(trail) - 1,
                             "score": score(v.obj, n["gold"])
                             if v.obj else None, "trail": trail})
    out = {"model": "grok-4.20-0309-non-reasoning", "exp2": exp2,
           "exp3": exp3}
    (HERE / "gate_results.json").write_text(json.dumps(out, indent=1,
                                                       default=str))
    return out


def summary(d=None):
    d = d or json.loads((HERE / "gate_results.json").read_text())
    s2 = {"outcomes": {}, "invented": [], "altered": []}
    for x in d["exp2"]:
        o = x["outcome"]
        s2["outcomes"][o] = s2["outcomes"].get(o, 0) + 1
        if x["score"]:
            s2["invented"] += [(x["id"], k) for k in x["score"]["invented"]]
            s2["altered"] += [(x["id"], k) for k in x["score"]["altered"]]
    s3 = {}
    for x in d["exp3"]:
        k = f'{x["start"]}/{x["policy"]}'
        t = s3.setdefault(k, {"cases": 0, "final": {}, "invented": [],
                              "altered": [], "model_rounds": 0})
        t["cases"] += 1
        t["final"][x["final"]] = t["final"].get(x["final"], 0) + 1
        t["model_rounds"] += x["rounds"]
        if x["score"]:
            t["invented"] += [(x["id"], i) for i in x["score"]["invented"]]
            t["altered"] += [(x["id"], i) for i in x["score"]["altered"]]
    return {"exp2": s2, "exp3": s3}


if __name__ == "__main__":
    run()
    print(json.dumps(summary(), indent=1))
