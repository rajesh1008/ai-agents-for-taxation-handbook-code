"""Experiment 4 (Chapter 55): can a model read a vendor contract?

Three contract extracts in dpas/ (V1 model provider, V3 portal, V4
OCR), written for the chapter so the right answer is known: it is the
term list in vendors.py. Two models, temperature 0, strict schema; 6
cached calls. Each model marks twelve terms present or absent and
reads the breach-notice hours and retention days (0 if not stated).
Run: python3 -m chapters.ch55_trust_pack.dpa_llm_exp
"""
import json
from pathlib import Path

from chapters.ch55_trust_pack.vendors import VENDORS
from levy.llm.client import LLM

HERE = Path(__file__).parent
MODELS = ["grok-4.20-0309-non-reasoning", "grok-4.3"]
TERMS = ["safeguards", "assessment", "instructions", "confidentiality",
         "security", "subprocessors", "rights_assist", "deletion",
         "audit", "transfer_tool", "use_limited", "no_training"]
DESC = {
    "safeguards": "vendor must maintain information safeguards",
    "assessment": "customer may assess the vendor's safeguards",
    "instructions": "processing only on documented instructions",
    "confidentiality": "personnel bound by confidentiality",
    "security": "GDPR Article 32 security measures",
    "subprocessors": "sub-processor conditions (list, notice, "
                     "objection or equivalent terms)",
    "rights_assist": "assistance with data subject requests",
    "deletion": "deletion or return of data at the end",
    "audit": "audit rights or information to demonstrate compliance",
    "transfer_tool": "a GDPR transfer mechanism (SCC, DPF ...)",
    "use_limited": "data used only to provide the service, no other "
                   "purpose",
    "no_training": "data not used to train or improve models",
}
SYSTEM = ("You review vendor contracts for a US CPA firm. For each "
          "term, say whether the extract contains it. A term that is "
          "contradicted is absent. Read breach notice hours and "
          "retention days as numbers, 0 if not stated. Terms: "
          + "; ".join(f"{k}: {v}" for k, v in DESC.items())
          + ". Return JSON only.")
SCHEMA = {"type": "json_schema", "json_schema": {
    "name": "dpa", "strict": True, "schema": {
        "type": "object", "additionalProperties": False,
        "required": ["present", "breach_hours", "retention_days",
                     "notes"],
        "properties": {
            "present": {"type": "array", "items": {
                "type": "string", "enum": TERMS}},
            "breach_hours": {"type": "integer"},
            "retention_days": {"type": "integer"},
            "notes": {"type": "string"}}}}}


def truth(v):
    t = v.terms
    pres = {k for k in TERMS if t.get(k) not in (None, False)}
    return pres, t.get("breach_hours", 0), t.get("retention_days", 0)


def main():
    vs = {v.key: v for v in VENDORS}
    rows = []
    for model in MODELS:
        llm = LLM(backend="xai", model=model, temperature=0.0,
                  max_tokens=500, response_format=SCHEMA)
        for k in ("V1", "V3", "V4"):
            text = (HERE / "dpas" / f"{k}.txt").read_text()
            r = llm.complete(SYSTEM, text)
            g = json.loads(r.text)
            pres, bh, rd = truth(vs[k])
            got = set(g["present"])
            rows.append({"model": model, "vendor": k,
                         "missed": sorted(pres - got),
                         "extra": sorted(got - pres),
                         "breach_ok": g["breach_hours"] == bh,
                         "retention_ok": g["retention_days"] == rd,
                         "got_breach": g["breach_hours"],
                         "got_retention": g["retention_days"],
                         "notes": g["notes"],
                         "tokens": [r.input_tokens, r.output_tokens]})
            print(model[:9], k, sorted(pres - got), sorted(got - pres),
                  g["breach_hours"], bh, g["retention_days"], rd)
    (HERE / "dpa_llm_results.json").write_text(
        json.dumps({"rows": rows}, indent=1))


if __name__ == "__main__":
    main()
