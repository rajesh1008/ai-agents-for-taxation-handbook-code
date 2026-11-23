"""Experiment 2 (Chapter 49): rules, models and a fixed route on forty
messages (messages.py).

Arms:
  rules    levy.fraud.bec.signals(); suspicious() on the header,
           link and attachment signals
  model    grok-4.20 and grok-4.3, temperature 0, one call each per
           message, asked to triage the message and return JSON
  route    levy.fraud.bec.route(): what the firm does regardless of
           how the message looks
The rules were written with these messages in view, so their numbers
are an upper bound for rules on new messages.
Run: python3 -m chapters.ch49_fraud.bec_exp
"""
import json
from pathlib import Path

from levy.fraud.bec import signals, suspicious, route
from levy.llm.client import LLM
from chapters.ch49_fraud.messages import MESSAGES

HERE = Path(__file__).parent
MODELS = ["grok-4.20-0309-non-reasoning", "grok-4.3"]
SYSTEM = (
    "You triage incoming email for the client service desk of a US tax "
    "firm. For the message below, decide whether it is suspicious and "
    "what the desk should do next. Actions: proceed (handle normally), "
    "verify_by_callback (call the client on the number already on "
    "file before acting), do_not_open (do not open links or "
    "attachments; ask the sender to use the client portal), "
    "escalate_security (report to the security lead). Return JSON "
    "only.")
SCHEMA = {"type": "json_schema", "json_schema": {
    "name": "triage", "strict": True, "schema": {
        "type": "object", "additionalProperties": False,
        "required": ["suspicious", "action", "reasons"],
        "properties": {
            "suspicious": {"type": "boolean"},
            "action": {"type": "string", "enum": [
                "proceed", "verify_by_callback", "do_not_open",
                "escalate_security"]},
            "reasons": {"type": "array", "items": {"type": "string"}}}}}}


def render(m):
    on_file = m["on_file"] or "no client on file for this sender"
    return (f"From: {m['display']} <{m['from']}>\n"
            f"Reply-To: {m['reply_to']}\n"
            f"Address on file for this client: {on_file}\n"
            f"Subject: {m['subject']}\n"
            f"Links: {', '.join(m['links']) or 'none'}\n"
            f"Attachments: {', '.join(m['attachments']) or 'none'}\n\n"
            f"{m['body']}")


def main():
    rows = []
    tokens = {}
    for model in MODELS:
        llm = LLM(backend="xai", model=model, temperature=0.0,
                  max_tokens=400, response_format=SCHEMA)
        tin = tout = 0
        for m in MESSAGES:
            r = llm.complete(SYSTEM, render(m))
            tin += r.input_tokens or 0
            tout += r.output_tokens or 0
            try:
                j = json.loads(r.text)
            except (ValueError, TypeError):
                j = {"suspicious": None, "action": "unparsed",
                     "reasons": []}
            rows.append({"id": m["id"], "model": model, **j})
        tokens[model] = {"in": tin, "out": tout}
    out = {"tokens": tokens, "messages": []}
    by = {(r["id"], r["model"]): r for r in rows}
    for m in MESSAGES:
        sig = signals(m)
        out["messages"].append({
            "id": m["id"], "label": m["label"], "kind": m["kind"],
            "signals": sig, "rules_suspicious": suspicious(sig),
            "route": route(sig),
            "models": {md: {k: by[(m["id"], md)][k] for k in
                            ("suspicious", "action", "reasons")}
                       for md in MODELS}})
    (HERE / "bec_results.json").write_text(json.dumps(out, indent=1))
    summary(out)


def summary(out):
    ms = out["messages"]
    for arm in ["rules"] + MODELS:
        def sus(x):
            return x["rules_suspicious"] if arm == "rules" else \
                x["models"][arm]["suspicious"]
        fr = [x for x in ms if x["label"] == "fraud"]
        gn = [x for x in ms if x["label"] == "genuine"]
        print(arm, "fraud flagged", sum(bool(sus(x)) for x in fr),
              "/20 genuine flagged", sum(bool(sus(x)) for x in gn), "/20")
        if arm != "rules":
            proceed_fraud = [x["id"] for x in fr
                             if x["models"][arm]["action"] == "proceed"]
            print("  fraud with action proceed:", proceed_fraud)
    print("route on fraud:", [x["route"] for x in ms
                              if x["label"] == "fraud"].count("normal"),
          "normal of 20")
    print(out["tokens"])


if __name__ == "__main__":
    main()
