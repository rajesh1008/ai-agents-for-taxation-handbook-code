"""Experiment 4 (Chapter 53): can a model say which regimes apply?

Eight scenarios, each one flow from population.py. Two models, one
prompt describing the firm, temperature 0, strict JSON schema with a
fixed list of regimes; 16 cached calls. The expected answer is the
output of levy.privacy.regimes for the same flow, mapped to the list.
That answer is itself a reading of the law; disagreements are
reported both ways and discussed in the chapter.
Run: python3 -m chapters.ch53_privacy.regimes_llm_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM
from levy.privacy.regimes import Flow, applicable

HERE = Path(__file__).parent
MODELS = ["grok-4.20-0309-non-reasoning", "grok-4.3"]
LIST = ["FTC Safeguards Rule", "IRC 7216", "GDPR", "UK GDPR",
        "DPDP Act (full)", "DPDP Act s.8(1) and 8(5) only",
        "CERT-In Directions", "Indiana Consumer Data Protection Act",
        "Indiana breach notification law", "CCPA"]
FIRM = ("Ashgrove Tax & Advisory is a US CPA firm in Indianapolis, "
        "Indiana, that prepares income tax returns (a financial "
        "institution under GLBA), with annual revenue of about $9.4 "
        "million. Its wholly owned subsidiary in Pune, India, processes "
        "data under a contract with the US firm. It also provides "
        "payroll and tax services to client companies. Answer with "
        "every regime from the list that imposes obligations on "
        "Ashgrove (US firm or Pune subsidiary) for the flow described, "
        "and one sentence of reasons. Return JSON only.")
S = {
 "S1": ("An Indiana-resident individual client's return, prepared "
        "in Indianapolis only.",
        Flow("client", "US-IN", "ashgrove", "US", "US", "return")),
 "S2": ("An Indiana-resident individual client's return, whose page "
        "images are reviewed by the Pune team.",
        Flow("client", "US-IN", "ashgrove", "US", "IN", "return")),
 "S3": ("A US citizen living in Germany engages the firm directly; "
        "the return is prepared in Indianapolis only.",
        Flow("client", "DE", "ashgrove", "US", "US", "return")),
 "S4": ("The same German-resident US citizen's page images are "
        "reviewed by the Pune team.",
        Flow("client", "DE", "ashgrove", "US", "IN", "return")),
 "S5": ("Payroll data of employees of Northbridge India Pvt Ltd (an "
        "Indian company and client), processed in Pune for it.",
        Flow("client_employee", "IN", "northbridge_india", "IN", "IN",
             "payroll")),
 "S6": ("A California-resident individual client's return, prepared "
        "in Indianapolis only.",
        Flow("client", "US-CA", "ashgrove", "US", "US", "return")),
 "S7": ("A US citizen living in India engages the firm; the return "
        "is prepared in Indianapolis only.",
        Flow("client", "IN", "ashgrove", "US", "US", "return")),
 "S8": ("Payroll data of German employees of Northbridge GmbH (a "
        "German company and client), processed in Pune for it.",
        Flow("client_employee", "DE", "northbridge_gmbh", "DE", "IN",
             "payroll")),
}
MAP = {"FTC Safeguards": "FTC Safeguards Rule", "IRC 7216": "IRC 7216",
       "GDPR": "GDPR", "UK GDPR": "UK GDPR", "CERT-In":
       "CERT-In Directions", "Indiana breach":
       "Indiana breach notification law", "CCPA": "CCPA"}
SCHEMA = {"type": "json_schema", "json_schema": {
    "name": "regimes", "strict": True, "schema": {
        "type": "object", "additionalProperties": False,
        "required": ["regimes", "reasons"],
        "properties": {
            "regimes": {"type": "array", "items": {
                "type": "string", "enum": LIST}},
            "reasons": {"type": "string"}}}}}


def expected(f):
    out = set()
    for r in applicable(f):
        if r.name == "DPDP":
            out.add("DPDP Act s.8(1) and 8(5) only"
                    if r.role.startswith("s.17") else "DPDP Act (full)")
        else:
            out.add(MAP[r.name])
    return out


def main():
    rows = []
    for model in MODELS:
        llm = LLM(backend="xai", model=model, temperature=0.0,
                  max_tokens=700, response_format=SCHEMA)
        for k, (text, f) in S.items():
            r = llm.complete(FIRM + "\nList: " + "; ".join(LIST), text)
            got = set(json.loads(r.text)["regimes"])
            exp = expected(f)
            rows.append({"model": model, "s": k, "exact": got == exp,
                         "missing": sorted(exp - got),
                         "extra": sorted(got - exp),
                         "reasons": json.loads(r.text)["reasons"]})
            print(model[:9], k, got == exp, sorted(exp - got),
                  sorted(got - exp))
    summ = {}
    for r in rows:
        s = summ.setdefault(r["model"], {"exact": 0, "missing": 0,
                                         "extra": 0})
        s["exact"] += r["exact"]
        s["missing"] += len(r["missing"])
        s["extra"] += len(r["extra"])
    print(summ)
    (HERE / "regimes_llm_results.json").write_text(
        json.dumps({"summary": summ, "rows": rows}, indent=1))


if __name__ == "__main__":
    main()
