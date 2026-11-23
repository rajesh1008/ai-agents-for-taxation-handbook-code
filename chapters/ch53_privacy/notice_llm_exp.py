"""Side check (Chapter 53): a model reviews the draft privacy notice.

Martin's first draft of the EU/UK notice, with the retention sentence
that cites US law as the reason, is sent to one model with the plain
request a firm would make. One cached call. The chapter reports which
suggestions touched the retention ground.
Run: python3 -m chapters.ch53_privacy.notice_llm_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM

HERE = Path(__file__).parent
DRAFT = (
    "How we use your information. Ashgrove Tax & Advisory, "
    "Indianapolis, Indiana, is the controller of the personal data you "
    "give us to prepare your US tax returns. We process it to perform "
    "our engagement with you. With your separate written consent, we "
    "also disclose it to our contracted AI model provider in the "
    "United States and to our subsidiary in Pune, India, to help "
    "prepare your return; you can withdraw either consent at any time.\n"
    "Where your data goes. Your data is processed in the United States "
    "and, if you consent, in India. Transfers to India are made under "
    "the European Commission's standard contractual clauses.\n"
    "How long we keep it. We keep your documents and the copy of your "
    "return as US law requires, normally until three years after "
    "filing. Copies the AI tools make are deleted within eighteen "
    "months of our last work for you.\n"
    "Your rights. You may ask for a copy of your data, its correction "
    "or erasure, or restriction of its use. You may complain to a "
    "supervisory authority.")
SCHEMA = {"type": "json_schema", "json_schema": {
    "name": "review", "strict": True, "schema": {
        "type": "object", "additionalProperties": False,
        "required": ["suggestions"],
        "properties": {"suggestions": {"type": "array", "items": {
            "type": "string"}}}}}}


def main():
    llm = LLM(backend="xai", model="grok-4.20-0309-non-reasoning",
              temperature=0.0, max_tokens=900, response_format=SCHEMA)
    r = llm.complete("You are a GDPR specialist. Return JSON only.",
                     "Check this privacy notice, for clients of a US "
                     "tax firm who live in the EU, for GDPR "
                     "compliance. List concrete suggestions.\n\n" + DRAFT)
    sug = json.loads(r.text)["suggestions"]
    for i, s in enumerate(sug, 1):
        print(i, s)
    (HERE / "notice_llm_results.json").write_text(
        json.dumps({"suggestions": sug}, indent=1))


if __name__ == "__main__":
    main()
