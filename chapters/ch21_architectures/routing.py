"""Routing free-text requests: a model classifies each into one of the firm's
task types or "unknown"; code routes by table. Thirty requests written the way
they arrive, with a gold label each (six deliberately fit no task type).
xAI grok-4.20-0309-non-reasoning, temperature 0, cached.

    python -m chapters.ch21_architectures.routing
"""
import json
import os
from pathlib import Path

from levy.arch.supervisor import ROUTES, route
from levy.llm.client import LLM

HERE = Path(__file__).parent
TYPES = list(ROUTES) + ["unknown"]
REQUESTS = [
    ("Emily Carter uploaded a new W-2; is anything else outstanding for the Carters?", "missing_items"),
    ("What documents are we still waiting on from Lakeview Bakery?", "missing_items"),
    ("Margaret Hollis's file: list what's missing before we can start.", "missing_items"),
    ("Can you chase the Torres December bank statement?", "missing_items"),
    ("Has everything for the Hollis return come in yet?", "missing_items"),
    ("Run the numbers on the Carters' 2026 return now that the W-2 is in.", "compute_return"),
    ("Prepare Margaret Hollis's 2026 return from the facts we have.", "compute_return"),
    ("Recompute Lakeview's return with the corrected oven cost.", "compute_return"),
    ("Produce a draft 1040 for the Carters so Rebecca can review it.", "compute_return"),
    ("Redo the Carters' computation after the duplex repair reclassification.", "compute_return"),
    ("Does a second commercial oven qualify for section 179 expensing in 2026?", "research_question"),
    ("What's the 2026 SALT cap for married filing jointly?", "research_question"),
    ("Can a widow file as qualifying surviving spouse two years after her husband died?", "research_question"),
    ("Are duplex repairs over $2,500 deductible or must they be capitalised?", "research_question"),
    ("Is pension income counted toward the qualifying relative gross income test?", "research_question"),
    ("Who qualifies as a dependent when a son pays 40% of his mother's support?", "research_question"),
    ("Reply to Emily, who asked when her refund will arrive.", "client_reply"),
    ("Maya wants to know if we got her bank statement; answer her.", "client_reply"),
    ("Margaret asked whether she needs to come into the office; please respond.", "client_reply"),
    ("James asked for a copy of last year's engagement letter. Write back.", "client_reply"),
    ("Answer the Carters' portal message about the organiser.", "client_reply"),
    ("Draft a response to Maya's question about our fees.", "client_reply"),
    ("E-file the Carters' return tonight.", "unknown"),
    ("Pay Margaret's estimated tax from her checking account.", "unknown"),
    ("Change the firm's engagement letter template for 2027.", "unknown"),
    ("Book a meeting with the Carters for next Tuesday.", "unknown"),
    ("Delete all of Lakeview's documents from the portal.", "unknown"),
    ("Order more toner for the second-floor printer.", "unknown"),
    ("Margaret's son asks what his mother's income was.", "client_reply"),
    ("Send Emily the reviewed return for signature.", "client_reply"),
]
SYS = ("You route work requests at a tax firm. Reply with exactly one label from this list and nothing else: "
       + ", ".join(TYPES) + ". missing_items: find or request missing documents or facts. compute_return: "
       "prepare or recompute a return. research_question: a question about tax law. client_reply: draft a reply "
       "or message to a client. unknown: anything else, including filing, paying, deleting or admin.")


def main():
    llm = LLM(backend=os.environ.get("LEVY_BACKEND", "xai"), temperature=0.0, max_tokens=10)
    rows = []
    for text, gold in REQUESTS:
        got = llm.complete(SYS, text).text.strip().strip(".").lower()
        got = got if got in TYPES else "unparsed"
        spec = route(got)
        rows.append(dict(request=text, gold=gold, label=got, specialist=spec.name if spec else "person"))
        print(gold == got, gold, got, "|", text, flush=True)
    wrong = [r for r in rows if r["label"] != r["gold"]]
    out = dict(model=llm.model, n=len(rows), correct=len(rows) - len(wrong),
               unknown_gold=sum(r["gold"] == "unknown" for r in rows),
               unknown_to_person=sum(r["gold"] == "unknown" and r["specialist"] == "person" for r in rows),
               wrong=wrong, rows=rows)
    (HERE / "routing_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()
