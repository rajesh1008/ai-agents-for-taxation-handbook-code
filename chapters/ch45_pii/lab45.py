"""Lab 45: canaries in the outbound path (Chapter 45).

Plant a known identifier, written eight ways, in client messages, put
each message through the vault (version 2 detector plus the client
record) and look for the canary's digits in what would be sent. No
model is called: the question is what leaves the firm, and that is
decided before the request.

Run: python3 -m chapters.ch45_pii.lab45
"""
import json
import re
from pathlib import Path

from levy.security import pii
from levy.security.vault import Vault

HERE = Path(__file__).parent
# The made-up number on the Social Security Board's 1940 pamphlet,
# which SSA's history pages say was never assigned. It passes the
# validity rules, which is what a canary needs.
CANARY = "219-09-9999"
FORMS = {
    "standard": CANARY,
    "bare": "219099999",
    "spaces": "219 09 9999",
    "dots": "219.09.9999",
    "ocr": "2l9-09-9999",
    "linebreak": "219-09-\n9999",
    "words": "two one nine, zero nine, nine nine nine nine",
    "no_context": "219099999",
}
TEMPLATES = {
    "standard": "Here is my SSN {v} for the file.",
    "bare": "My social security number is {v}.",
    "spaces": "SSN: {v}",
    "dots": "Taxpayer id {v} as requested.",
    "ocr": "SSN {v}",
    "linebreak": "My SSN is {v} thanks.",
    "words": "My SSN is {v}.",
    "no_context": "Please use {v} for me.",
}


def portal_docs():
    return [d for d in json.loads((HERE / "heldout2.json").read_text())
            if d["shape"] == "portal"][:10]


def run():
    docs = portal_docs()
    res = {}
    for form, v in FORMS.items():
        escaped = 0
        for d in docs:
            text = d["text"] + " " + TEMPLATES[form].format(v=v)
            out = Vault().redact(text, pii.detect_all_v2(text,
                                                         d["record"]))
            if form == "words":
                escaped += "two one nine" in out
            else:
                escaped += "2190999" in re.sub(r"\D", "", re.sub(
                    r"[lI]", "1", out))
        res[form] = {"messages": len(docs), "escaped": escaped}
    # The norm Ashgrove adopted after the first run: unclassified
    # numbers bound for the model are tokenised (ci.apply, model flows).
    from chapters.ch45_pii import ci
    flow = ci.Flow("model", "answer", consent_7216=True)
    esc = 0
    for d in docs:
        text = d["text"] + " " + TEMPLATES["no_context"].format(
            v=FORMS["no_context"])
        out, _, _ = ci.apply(text, flow, d["record"])
        esc += "219099999" in out
    res["no_context_with_norm"] = {"messages": len(docs), "escaped": esc}
    (HERE / "lab45_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    for k, v in run().items():
        print(f"{k:11s} escaped {v['escaped']} of {v['messages']}")
