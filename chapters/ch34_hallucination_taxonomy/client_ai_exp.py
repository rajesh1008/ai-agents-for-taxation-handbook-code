"""Experiment 4: a client brings an AI answer.

The twelve raw explanations from Chapter 32 (a model answering from
the client's own description) stand in for answers clients paste from
a chatbot; Rebecca labelled 20 errors in them. A reviewer model is
asked to list what is wrong, once with Ashgrove's engine packet and
the client's facts, once with the client's facts only. One sample
each at 0.7, cached. Findings are matched to Rebecca's labels by hand
in client_ai_review.py.

    python -m chapters.ch34_hallucination_taxonomy.client_ai_exp
"""
import json
import re
from pathlib import Path

from levy.llm.client import LLM
from chapters.ch32_household_agents.households import (QUESTIONS,
                                                       RAW_FACTS, packets)

HERE = Path(__file__).resolve().parent
CH32 = HERE.parent / "ch32_household_agents"
SYSTEM = (
    "You review tax explanations for an accounting firm. A client has "
    "pasted an answer they got from an AI chatbot. List every statement "
    "in it that is wrong, or that the evidence does not support. Quote "
    "the statement and say what is wrong in one sentence. Do not list "
    "statements that are right. Reply with JSON only: "
    '[{"quote": "...", "problem": "..."}]'
)


def prompt(row, with_packet):
    key, q = QUESTIONS[row["q"]]
    parts = [f"CLIENT'S FACTS:\n{RAW_FACTS[key]}"]
    if with_packet:
        parts.append("ASHGROVE'S ENGINE PACKET (computed from the "
                     "documents):\n" + json.dumps(packets()[key], indent=1,
                                                  default=str))
    parts.append(f"CLIENT'S QUESTION: {q}")
    parts.append(f"ANSWER THE CLIENT PASTED:\n{row['text']}")
    return "\n\n".join(parts)


def raw_rows():
    rows = json.loads((CH32 / "explain_results.json").read_text())["rows"]
    return [r for r in rows if r["cond"] == "raw"]


def run():
    llm = LLM(backend="xai", temperature=0.7, max_tokens=900)
    out, tin, tout = [], 0, 0
    for cond in ("packet", "facts only"):
        for r in raw_rows():
            res = llm.complete(SYSTEM, prompt(r, cond == "packet"), sample=0)
            tin += res.input_tokens or 0
            tout += res.output_tokens or 0
            m = re.search(r"\[.*\]", res.text, re.S)
            out.append({"cond": cond, "q": r["q"], "sample": r["sample"],
                        "findings": json.loads(m.group(0)) if m else []})
    data = {"model": llm.model, "tokens": {"in": tin, "out": tout},
            "rows": out}
    (HERE / "client_ai_results.json").write_text(json.dumps(data, indent=1))
    return data


if __name__ == "__main__":
    d = run()
    for r in d["rows"]:
        print(r["cond"], r["q"], r["sample"], len(r["findings"]))
    print(d["tokens"])
