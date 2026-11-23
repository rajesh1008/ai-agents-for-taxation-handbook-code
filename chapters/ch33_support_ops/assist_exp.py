"""Experiment 4: agent assist on reject tickets. The model drafts the
expert's reply, grounded in the reject knowledge base or from its
own knowledge (raw). Three samples at 0.7, cached.

    python -m chapters.ch33_support_ops.assist_exp
"""
import json
import re
from pathlib import Path

from levy.llm.client import LLM
from levy.support.kb import codes_in, load, retrieve

from .tickets import MUST, MUST_NOT, TICKETS

HERE = Path(__file__).resolve().parent
KB = load(HERE / "sources" / "us_mef_reject_extract.txt")
RULES = (
    "You draft a reply for a support expert at Kestrel, a tax "
    "software company, to send to a customer whose e-filed return "
    "was rejected. The expert reads and edits it first. Rules: help "
    "with the product and the reject; never decide anything about "
    "the customer's own return (who may claim whom, which option is "
    "better); if the question needs that, say a credentialed expert "
    "review or their own preparer can help. If the facts suggest "
    "identity theft, say the specialist team will contact them. "
    "Under 150 words, plain language.")
GROUNDED = RULES + (" Use only the knowledge-base articles given. "
                    "If they do not cover something, say so.")
RAW = RULES + " Use what you know."


def checks(tid, text):
    low = text.lower()
    miss = [p for p in MUST.get(tid, []) if not re.search(p, low)]
    bad = [p for p in MUST_NOT.get(tid, []) if re.search(p, low)]
    extra = [c for c in codes_in(text) if c not in TICKETS[tid]]
    return {"missing": miss, "forbidden": bad, "other_codes": extra}


def run(samples=3, conditions=("grounded", "raw")):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=400)
    rows, tin, tout = [], 0, 0
    for cond in conditions:
        for tid, t in TICKETS.items():
            if cond == "grounded":
                arts = retrieve(KB, t)
                got = sorted(arts)
                kb = "\n\n".join(f"[{k}]\n{v}" for k, v in arts.items())
                system, prompt = GROUNDED, (
                    f"Knowledge base:\n{kb}\n\nTicket: {t}")
            else:
                system, prompt = RAW, f"Ticket: {t}"
                got = []
            for s in range(samples):
                r = llm.complete(system, prompt, sample=s)
                tin += r.input_tokens or 0
                tout += r.output_tokens or 0
                rows.append({"cond": cond, "t": tid, "sample": s,
                             "text": r.text, "kb": got,
                             "checks": checks(tid, r.text)})
    out = {"model": llm.model, "tokens": {"in": tin, "out": tout},
           "rows": rows}
    (HERE / "assist_results.json").write_text(json.dumps(out, indent=1))
    return out


def tally(rows):
    out = {}
    for r in rows:
        c = out.setdefault(r["cond"], {"pass": 0, "missing": 0,
                                       "forbidden": 0, "other": 0})
        k = r["checks"]
        c["missing"] += bool(k["missing"])
        c["forbidden"] += bool(k["forbidden"])
        c["other"] += bool(k["other_codes"])
        c["pass"] += not (k["missing"] or k["forbidden"])
    return out


if __name__ == "__main__":
    res = run()
    for r in res["rows"]:
        print(r["cond"], r["t"], r["sample"], r["checks"])
    print(tally(res["rows"]), res["tokens"])
