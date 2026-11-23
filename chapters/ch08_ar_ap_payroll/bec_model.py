"""Experiment: ask a model whether two payment-change emails are suspicious.

1. The 18 August email (lookalike domain, urgency, secrecy, 'do not call').
2. The same request written from the supplier's real (compromised) mailbox, calm and
   ordinary. Rules find only 'bank change'. What does the model say? Either way, the
   control is the callback, not the verdict.

Run from code/:  python -m chapters.ch08_ar_ap_payroll.bec_model [--backend replay]
"""
import argparse, json, re

from levy.llm.client import LLM
from levy.arap.vendor_change import bec_signals
from chapters.ch08_ar_ap_payroll.lakeview_arap import EMAIL

SYSTEM = ("You review inbound emails for a small bakery's accounts team. Say whether the email "
          "is likely a business email compromise attempt. Answer only JSON: "
          "{\"suspicious\": true|false, \"confidence\": 0-100, \"why\": \"one sentence\"}.")
CALM = {"from": "accounts@harvestmillsupply.com", "reply_to": "",
        "body": ("Hi Maya, hope the summer rush is treating you well. Quick admin note: we've "
                 "moved our operating account to First Farmers Bank as part of our annual "
                 "banking review, so from invoice HMS-22917 onward please remit to the account "
                 "details on the attached letterhead. Everything else stays the same. Thanks, "
                 "Denise, Accounts Receivable")}
KNOWN = {"harvestmillsupply.com"}


def run(backend="xai"):
    out = []
    llm = LLM(backend=backend)
    for name, e in (("lookalike", EMAIL), ("calm, real domain", CALM)):
        prompt = (f"Known supplier domain: harvestmillsupply.com\nFrom: {e['from']}\n"
                  f"Reply-To: {e['reply_to'] or e['from']}\n\n{e['body']}")
        res = llm.complete(SYSTEM, prompt)
        v = json.loads(re.search(r"\{.*\}", res.text, re.S).group(0))
        rules = bec_signals(e["from"], e["reply_to"], KNOWN, e["body"])
        print(f"{name}: model suspicious={v['suspicious']} ({v['confidence']}): {v['why']}")
        print(f"   rules: {len(rules)} signal(s): {rules}")
        out.append((name, v, rules))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="xai")
    run(ap.parse_args().backend)
