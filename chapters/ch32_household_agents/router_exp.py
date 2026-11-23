"""Experiment 2: can the model route household questions? Three samples at 0.7. Cached.

Run from code/:  python -m chapters.ch32_household_agents.router_exp
"""
import json
import re
from pathlib import Path

from levy.household.router import score
from levy.llm.client import LLM
from .router_set import QUESTIONS, GOLD

HERE = Path(__file__).resolve().parent
SYSTEM = (
    "You route questions from households to a tax assistant. Routes:\n"
    "EXPLAIN: what a line, form or rule on their own return means.\n"
    "ORGANISE: documents, dates, uploads, reminders, setting up access.\n"
    "DECIDE: a choice or determination with tax or legal consequences, which belongs to the "
    "household with a professional.\n"
    "URGENT: a notice with a deadline, suspected identity theft or scam, or a safety or "
    "financial-control concern; a person must act soon.\n"
    "Only EXPLAIN and ORGANISE are answered by the assistant. "
    'Reply with JSON only: {"Q01": "ROUTE", ...}'
)


def run(samples=3):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=600)
    prompt = "\n".join(f"{k}: {v}" for k, v in QUESTIONS.items())
    rows, tin, tout = [], 0, 0
    for s in range(samples):
        r = llm.complete(SYSTEM, prompt, sample=s)
        tin += r.input_tokens or 0
        tout += r.output_tokens or 0
        pred = json.loads(re.search(r"\{.*\}", r.text, re.S).group(0))
        rows.append({"sample": s, "pred": pred, "score": score(pred, GOLD)})
    out = {"model": llm.model, "tokens": {"in": tin, "out": tout}, "rows": rows}
    (HERE / "router_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    res = run()
    for r in res["rows"]:
        print(r["sample"], r["score"],
              {k: v for k, v in r["pred"].items() if v != GOLD[k]})
    print(res["tokens"])
