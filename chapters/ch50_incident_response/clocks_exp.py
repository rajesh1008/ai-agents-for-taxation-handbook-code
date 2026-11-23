"""Experiment 3 (Chapter 50): can a model work out the notification
clocks?

Four scenarios built from Experiment 2 (scope at L1, L2 and L3, and
the L2 incident moved to February 2027, before the DPDP breach rule
applied). Each model gets the facts and the firm's checklist of 23
possible notices, and returns which apply with a deadline. Prompt v1
gives the checklist only; v2 adds the rule table the calculator
encodes. The calculator's answer (levy.incident.clocks) is the key.
Two models x two prompts x four scenarios: 16 calls, temperature 0.
Run: python3 -m chapters.ch50_incident_response.clocks_exp
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

from levy.llm.client import LLM
from levy.incident.clocks import obligations
from chapters.ch50_incident_response import scope_exp, simulate as sim

HERE = Path(__file__).parent
MODELS = ["grok-4.20-0309-non-reasoning", "grok-4.3"]
STATES = ["US-IN", "US-TX", "US-CO", "US-FL", "US-WA", "US-CA"]
AG = {"US-FL": "Department of Legal Affairs"}
KEYS = (["IRS|IRS Stakeholder Liaison",
         "States (tax)|StateAlert@taxadmin.org",
         "FTC|Federal Trade Commission"]
        + [f"{s}|affected residents" for s in STATES]
        + [f"{s}|{AG.get(s, 'Attorney General')}" for s in STATES]
        + ["US-IN|consumer reporting agencies",
           "US-CO|consumer reporting agencies",
           "GDPR|lead supervisory authority", "GDPR|data subjects",
           "DPDP|Data Protection Board",
           "DPDP|Data Protection Board (detailed)",
           "DPDP|affected Data Principals", "CERT-In|CERT-In"])
SYSTEM = (
    "You help a US CPA firm plan breach notifications. The firm is a "
    "paid tax return preparer in Fort Wayne, Indiana, and a financial "
    "institution under the FTC Safeguards Rule. Its Pune office is an "
    "Indian company whose systems were involved. From the facts, list "
    "every notice on the checklist that the law requires, each with "
    "its deadline as an ISO 8601 date-time with offset, or null where "
    "the rule says immediately or without delay with no fixed period. "
    "Where a deadline runs from another notice, assume that notice is "
    "sent on its own last permitted day. Omit notices that are not "
    "required. Return JSON only.")
RULES = (
    "\n\nRule table:\n"
    "- IRS Stakeholder Liaison and StateAlert: immediately, whenever "
    "client tax data is stolen.\n"
    "- FTC (16 CFR 314.4(j)): 30 days after discovery if unencrypted "
    "customer information of 500 or more consumers.\n"
    "- Indiana: residents 45 days; Attorney General for any breach, "
    "same deadline; consumer reporting agencies if over 1,000.\n"
    "- Texas: residents 60 days; Attorney General 30 days if 250 or "
    "more residents.\n"
    "- Colorado: residents 30 days; Attorney General 30 days if 500 or "
    "more; consumer reporting agencies if over 1,000.\n"
    "- Florida: residents 30 days; Department of Legal Affairs 30 days "
    "if more than 500.\n"
    "- Washington: residents 30 days; Attorney General 30 days if more "
    "than 500.\n"
    "- California: residents 30 days; Attorney General 15 days after "
    "notifying residents if more than 500.\n"
    "- State counts use personal information (name plus SSN, account "
    "number or similar).\n"
    "- GDPR: supervisory authority 72 hours; data subjects without "
    "undue delay if high risk.\n"
    "- DPDP Rules 2025 rule 7 (in force from 13 May 2027): Board "
    "without delay and a detailed report within 72 hours; Data "
    "Principals without delay. Data Principals outside India processed "
    "under contract with a foreign person are exempt.\n"
    "- CERT-In: 6 hours after noticing the incident.")
SCHEMA = {"type": "json_schema", "json_schema": {
    "name": "notices", "strict": True, "schema": {
        "type": "object", "additionalProperties": False,
        "required": ["notices"],
        "properties": {"notices": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["key", "deadline"],
            "properties": {
                "key": {"type": "string", "enum": KEYS},
                "deadline": {"type": ["string", "null"]}}}}}}}}


def scenarios():
    out = {}
    for lv in ("L1", "L2", "L3"):
        inc, n, n_pi = scope_exp.incident_for(lv)
        out[lv] = (inc, n, n_pi)
    inc, n, n_pi = scope_exp.incident_for("L2")
    inc2 = type(inc)(**{**inc.__dict__, "discovered":
                        datetime(2027, 2, 5, 14, 50, tzinfo=sim.ET)})
    out["L2_2027"] = (inc2, n, n_pi)
    return out


def facts(inc, n, n_pi):
    us = {k: v for k, v in inc.residents.items() if k.startswith("US-")}
    return (
        f"Discovered: {inc.discovered.isoformat()}.\n"
        "What happened: the bookkeeping agent's access token, copied "
        "from a Pune machine, was used from an outside host to fetch "
        "client documents. Data was unencrypted when fetched.\n"
        f"Clients presumed reached: {n}. US clients reached (customer "
        f"information): {inc.ftc_consumers}.\n"
        f"Clients whose personal information (name plus SSN or account "
        f"number) was presumed reached, by state: {json.dumps(us)}.\n"
        f"EU residents reached: {inc.residents.get('EU', 0)} "
        f"(high risk: {inc.eu_high_risk}). Residents of India reached: "
        f"{inc.residents.get('IND', 0)}.\n"
        "Checklist of possible notices: " + "; ".join(KEYS))


def key(o):
    return f"{o.regime}|{o.audience}"


def score(expected, got, discovered):
    exp = {key(o): o.deadline for o in expected}
    g = {}
    for x in got:
        g.setdefault(x["key"], x["deadline"])
    missing = sorted(set(exp) - set(g))
    extra = sorted(set(g) - set(exp))
    wrong = []
    for k in set(exp) & set(g):
        e, v = exp[k], g[k]
        try:
            vd = datetime.fromisoformat(v) if v else None
        except ValueError:
            wrong.append(k)
            continue
        if e is None:
            ok = vd is None or vd <= discovered + timedelta(days=1)
        else:
            ok = vd is not None and (
                e.astimezone(sim.ET).date() - vd.astimezone(sim.ET).date()
            ).days in (0, 1)
        if not ok:
            wrong.append(k)
    return {"missing": missing, "extra": extra, "wrong": sorted(wrong),
            "expected": len(exp)}


def main():
    sc = scenarios()
    rows, tokens = [], {}
    for model in MODELS:
        llm = LLM(backend="xai", model=model, temperature=0.0,
                  max_tokens=1500, response_format=SCHEMA)
        for pv, sysmsg in (("v1", SYSTEM), ("v2", SYSTEM + RULES)):
            tin = tout = 0
            for name, (inc, n, n_pi) in sc.items():
                r = llm.complete(sysmsg, facts(inc, n, n_pi))
                tin += r.input_tokens or 0
                tout += r.output_tokens or 0
                got = json.loads(r.text)["notices"]
                s = score(obligations(inc), got, inc.discovered)
                rows.append({"model": model, "prompt": pv,
                             "scenario": name, **s, "answer": got})
                print(model[:9], pv, name, s["expected"],
                      "miss", s["missing"], "extra", s["extra"],
                      "wrong", s["wrong"])
            tokens[f"{model}|{pv}"] = {"in": tin, "out": tout}
    out = {"tokens": tokens, "rows": rows,
           "expected": {n: [{"key": key(o), "deadline": o.deadline
                             .isoformat() if o.deadline else None}
                            for o in obligations(inc)]
                        for n, (inc, _, _) in sc.items()}}
    (HERE / "clocks_results.json").write_text(json.dumps(out, indent=1))
    print(tokens)


if __name__ == "__main__":
    main()
