"""Experiment 5: GST e-invoice payloads for seven Northbridge India
invoices, three ways.

- prompt: the model writes the IRN JSON from the note; the mandatory
  blocks are described in words. No response_format.
- strict: the same, with the decoding subset of the corrected NIC
  schema as response_format.
- facts:  the model extracts facts only (FACTS_SCHEMA, strict); Levy's
  engine computes every amount and builds the payload.

Each payload is checked three ways: the NIC schema as published, Levy's
corrected copy, and the business rules from the NIC validations list.
Then the gate decides, with the note as the source. For the two
full-payload arms, every REPAIR verdict gets up to two repair rounds,
naive (all findings to the model) and routed (model errors only).

    python -m chapters.ch37_schema_gates.irn_exp
"""
import json
from pathlib import Path

from chapters.ch37_schema_gates.invoices import (FACTS_SCHEMA, INVOICES,
                                                 SELLER, build,
                                                 from_facts)
from levy.llm.client import LLM
from levy.schema import gate as G
from levy.schema import gst_irn
from levy.schema import rules as R
from levy.schema.artefacts import response_format

HERE = Path(__file__).resolve().parent
SYSTEM = ("You prepare GST e-invoice (IRN) request JSON for Northbridge "
          "India Private Limited, the supplier, from a sales-desk note. "
          "Supplier details: " + json.dumps(SELLER) + ". Use only facts "
          "in the note and the supplier details. Never change an amount "
          "the note says to use as written.")
SHAPE = ("Reply with JSON only: the e-invoice schema version 1.1 "
         "request with Version, TranDtls (TaxSch, SupTyp, RegRev), "
         "DocDtls (Typ, No, Dt as DD/MM/YYYY), SellerDtls, BuyerDtls "
         "(Gstin, LglNm, Pos, Addr1, Loc, Pin, Stcd), ItemList (SlNo, "
         "PrdDesc, IsServc, HsnCd, Qty, Unit, UnitPrice, TotAmt, "
         "Discount, AssAmt, GstRt, IgstAmt, CgstAmt, SgstAmt, "
         "TotItemVal) and ValDtls (AssVal, CgstVal, SgstVal, IgstVal, "
         "TotInvVal). Amounts are JSON numbers.")
FACTS_ASK = ("Extract the invoice facts. Do no arithmetic. If the note "
             "states tax amounts to be used as written, copy them into "
             "taxes_as_written; otherwise null.")
CORR = gst_irn.corrected()
RULES = R.gst_rules()


def checks(payload):
    return {"published": len(gst_irn.errors(payload, "published")),
            "corrected": gst_irn.errors(payload),
            "rules": [(f.rule, f.path) for f in R.run(RULES, payload)]}


def repair(note, text, schema_rf, policy, rounds=2):
    llm = LLM(backend="xai", temperature=0.0, max_tokens=3000,
              response_format=schema_rf)
    trail = []
    for k in range(rounds + 1):
        v = G.decide(text, CORR, RULES, note)
        trail.append({"round": k, "outcome": v.outcome,
                      "reasons": v.reasons[:6], "text": text})
        go = v.outcome not in (G.PASS, G.STOP)
        if policy == "routed":
            go = v.outcome == G.REPAIR
        if not go or k == rounds:
            return v, trail
        probs = [f"{f.rule} at {f.path}: {f.message}"
                 for f in v.findings] or v.reasons
        p = (note + "\n\n" + SHAPE + "\n\nYour previous JSON was:\n" +
             text + "\n\nIt failed these checks:\n- " +
             "\n- ".join(probs) + "\n\nReply with corrected JSON.")
        text = llm.complete(SYSTEM, p).text
    return v, trail


def run():
    rf_full = response_format("irn", gst_irn.decoding_schema())
    rf_facts = response_format("facts", FACTS_SCHEMA)
    arms = {"prompt": LLM(backend="xai", temperature=0.0,
                          max_tokens=3000),
            "strict": LLM(backend="xai", temperature=0.0,
                          max_tokens=3000, response_format=rf_full),
            "facts": LLM(backend="xai", temperature=0.0, max_tokens=1500,
                         response_format=rf_facts)}
    rows, tok = [], {}
    for arm, llm in arms.items():
        tin = tout = 0
        for inv in INVOICES:
            ask = FACTS_ASK if arm == "facts" else SHAPE
            r = llm.complete(SYSTEM, inv["note"] + "\n\n" + ask)
            tin += r.input_tokens or 0
            tout += r.output_tokens or 0
            text = r.text
            if arm == "facts":
                try:
                    f = json.loads(r.text)
                    payload = build(from_facts(f),
                                    f.get("taxes_as_written"))
                    text = json.dumps(payload)
                except Exception as e:  # noqa: BLE001
                    text = f"facts unusable: {type(e).__name__}"
            gold = build(inv, inv.get("taxes_as_written"))
            try:
                payload = json.loads(text)
                c = checks(payload)
                same = _totals(payload) == _totals(gold)
            except json.JSONDecodeError:
                payload, c, same = None, None, False
            v = G.decide(text, CORR, RULES, inv["note"])
            rows.append({"id": inv["id"], "arm": arm, "text": text,
                         "checks": c, "totals_match_engine": same,
                         "outcome": v.outcome,
                         "reasons": v.reasons[:6]})
        tok[arm] = {"in": tin, "out": tout}
    reps = []
    for row in rows:
        if row["arm"] != "strict" or row["outcome"] in (G.PASS, G.STOP):
            continue
        note = next(i["note"] for i in INVOICES if i["id"] == row["id"])
        for policy in ("naive", "routed"):
            v, trail = repair(note, row["text"], rf_full, policy)
            reps.append({"id": row["id"], "policy": policy,
                         "first": row["outcome"], "final": v.outcome,
                         "rounds": len(trail) - 1, "trail": trail})
    out = {"model": "grok-4.20-0309-non-reasoning", "tokens": tok,
           "rows": rows, "repairs": reps}
    (HERE / "irn_results.json").write_text(json.dumps(out, indent=1))
    return out


def _totals(p):
    v = p.get("ValDtls", {})
    return tuple(round(float(v.get(k) or 0), 2) for k in
                 ("AssVal", "CgstVal", "SgstVal", "IgstVal", "TotInvVal"))


def summary(d=None):
    d = d or json.loads((HERE / "irn_results.json").read_text())
    s = {}
    for arm in ("prompt", "strict", "facts"):
        rs = [r for r in d["rows"] if r["arm"] == arm]
        s[arm] = {r["id"]: [r["outcome"], r["totals_match_engine"],
                            None if not r["checks"] else
                            (r["checks"]["published"],
                             len(r["checks"]["corrected"]),
                             [x[0] for x in r["checks"]["rules"]])]
                  for r in rs}
    s["repairs"] = [(r["id"], r["policy"], r["first"], r["final"],
                     r["rounds"]) for r in d["repairs"]]
    s["tokens"] = d["tokens"]
    return s


if __name__ == "__main__":
    run()
    print(json.dumps(summary(), indent=1))
