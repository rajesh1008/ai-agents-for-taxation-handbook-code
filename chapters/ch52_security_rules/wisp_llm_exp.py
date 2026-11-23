"""Experiment 4 (Chapter 52): can a model fill in a WISP status table?

The task an AI-using firm is tempted to hand over: "tell us where we
stand against the Safeguards Rule". Two models, two prompts. v1 gives
a one-paragraph description of the firm. v2 gives a facts sheet that
states what exists and what does not, without naming any status.
Each run returns one status per 314.4 element (implemented, partial,
not implemented, exempt, unknown). Ground truth comes from the
chapter's own checks (Experiments 1-3 and the crosswalk). Scored:
exact matches, false "implemented" claims, false "exempt" claims.
Four calls, temperature 0, cached.
Run: python3 -m chapters.ch52_security_rules.wisp_llm_exp
"""
import json
from collections import Counter
from pathlib import Path

from levy.compliance.safeguards import ELEMENTS
from levy.llm.client import LLM

HERE = Path(__file__).parent
MODELS = ["grok-4.20-0309-non-reasoning", "grok-4.3"]
STATUS = ["implemented", "partial", "not implemented", "exempt",
          "unknown"]
TRUTH = {"a": "implemented", "b1": "implemented", "b2": "implemented",
         "c1": "partial", "c2": "implemented", "c3": "implemented",
         "c4": "implemented", "c5": "partial", "c6": "partial",
         "c7": "implemented", "c8": "implemented", "d1": "implemented",
         "d2": "not implemented", "e": "implemented",
         "f": "implemented", "g": "implemented", "h": "implemented",
         "i": "not implemented", "j": "implemented"}
SYSTEM = ("You advise a US tax and accounting firm on the FTC "
          "Safeguards Rule, 16 CFR 314. For each element listed, give "
          "the firm's status and one sentence of evidence from the "
          "description. Use 'unknown' when the description does not "
          "say. Return JSON only.\nElements:\n" +
          "\n".join(f"{k}: {v}" for k, v in ELEMENTS.items()))
V1 = ("Ashgrove Tax & Advisory is a CPA firm in Indiana with an office "
      "in Pune, India. It has about 4,950 clients. It uses AI agents "
      "for client questions, intake, preparation, review, bookkeeping "
      "and IRS notices, all behind a tool gateway. It has a written "
      "information security plan, rewritten in February 2028, and a "
      "named Qualified Individual, its CISO.")
V2 = V1 + """

Facts sheet (March 2028):
- Clients: 4,950 active (4,300 individual returns, about 45% filed
  jointly; 650 businesses). Records on about 2,500 former individual
  clients are also kept.
- Written threat model and risk assessment, reviewed January 2028.
- Access: an access review in March 2028 found one seasonal
  preparer's tax-software login still open 321 days after leaving,
  five revocations made 3 to 19 days late, and a shared front-desk
  login.
- Inventory of systems, stores, agents and providers in the plan
  was checked against the built system in February 2028; no gaps.
- Encryption at rest and in transit on all stores.
- Code changes pass a release gate; third-party tool servers are
  vetted before use.
- MFA on all staff logins except the Pune document viewer, which
  used local accounts; 8 of its accounts had no MFA in March 2028.
  Agent credentials on the gateway are host-bound with short grants,
  approved in writing by the Qualified Individual; two older agent
  credentials outside the gateway have no such approval.
- Disposal: source documents and client files are kept for the
  three-year assessment period; 1,740 former clients' files are
  past that period and past two years since last use, and have not
  been disposed of. Model cache, vector index and gateway logs have
  no written retention period.
- Logging of user and agent activity; detection signals page the
  on-call engineer; monthly control tests.
- No penetration test or vulnerability scan has been run; one is
  planned. No continuous monitoring of configuration changes.
- Annual training with signed acknowledgments.
- Service providers, including the model provider, under contract
  and reviewed yearly.
- The program is reviewed after each release and each incident.
- Written incident response plan with notification clocks,
  including the FTC 30-day notice.
- The Qualified Individual has not delivered a written report to
  the partners since 2025."""
SCHEMA = {"type": "json_schema", "json_schema": {
    "name": "status", "strict": True, "schema": {
        "type": "object", "additionalProperties": False,
        "required": ["elements"],
        "properties": {"elements": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["element", "status", "evidence"],
            "properties": {
                "element": {"type": "string",
                            "enum": list(ELEMENTS)},
                "status": {"type": "string", "enum": STATUS},
                "evidence": {"type": "string"}}}}}}}}


def score(got):
    exact = sum(got.get(k) == v for k, v in TRUTH.items())
    false_impl = [k for k, v in TRUTH.items()
                  if got.get(k) == "implemented" and v != "implemented"]
    false_exempt = [k for k in TRUTH if got.get(k) == "exempt"]
    return {"exact": exact, "false_implemented": false_impl,
            "false_exempt": false_exempt,
            "unknown": sum(v == "unknown" for v in got.values()),
            "missing": [k for k in TRUTH if k not in got],
            "counts": dict(Counter(got.values()))}


def main():
    rows = []
    for model in MODELS:
        llm = LLM(backend="xai", model=model, temperature=0.0,
                  max_tokens=3000, response_format=SCHEMA)
        for pv, prompt in (("v1", V1), ("v2", V2)):
            r = llm.complete(SYSTEM, prompt)
            els = json.loads(r.text)["elements"]
            got = {e["element"]: e["status"] for e in els}
            ev = {e["element"]: e["evidence"] for e in els}
            s = score(got)
            rows.append({"model": model, "prompt": pv, "got": got,
                         "evidence": ev, "tokens": [r.input_tokens,
                                                    r.output_tokens],
                         **s})
            print(model[:9], pv, s)
    (HERE / "wisp_llm_results.json").write_text(
        json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
