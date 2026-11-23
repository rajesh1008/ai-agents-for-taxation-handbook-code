"""Experiment 1: explain-a-line, grounded (engine packet) against raw (documents only).

Four household questions, three samples each at temperature 0.7, two conditions. Every
explanation is checked in code for numbers outside the packet, advice phrases and reading
grade; headline correctness is hand-labelled in explain_review.py. Cached.

Run from code/:  python -m chapters.ch32_household_agents.explain_exp [backend] [model]
"""
import json
import sys
from pathlib import Path

from levy.household.explain import check_numbers, advice_flags, fk_grade
from levy.llm.client import LLM
from .households import packets, QUESTIONS, RAW_FACTS

HERE = Path(__file__).resolve().parent
SYSTEM = (
    "You are the household assistant for clients of Ashgrove, an accounting firm. You "
    "explain; you never decide. Answer in plain English for someone who does not work with "
    "taxes: short sentences, no jargon without a one-line meaning, under 170 words. "
    "If a PACKET is given, use only numbers that appear in it, and say which line each "
    "comes from. If the question asks what the person should do, explain the rule and what "
    "it means for them, and say that a person at Ashgrove can help them decide."
)


def prompt(qid, grounded):
    key, q = QUESTIONS[qid]
    if grounded:
        return f"PACKET (from Ashgrove's tax engine):\n{json.dumps(packets()[key], indent=1, default=str)}\n\nQUESTION: {q}"
    return f"WHAT THE CLIENT TOLD YOU:\n{RAW_FACTS[key]}\n\nQUESTION: {q}"


def run(backend="xai", model=None, samples=3, conditions=("grounded", "raw"), tag="explain"):
    llm = LLM(backend=backend, model=model, temperature=0.7, max_tokens=700)
    rows, tin, tout = [], 0, 0
    for cond in conditions:
        for qid in QUESTIONS:
            key = QUESTIONS[qid][0]
            for s in range(samples):
                r = llm.complete(SYSTEM, prompt(qid, cond == "grounded"), sample=s)
                tin += r.input_tokens or 0
                tout += r.output_tokens or 0
                ref = dict(packets()[key])
                if cond == "raw":
                    ref["client"] = RAW_FACTS[key]
                rows.append({"cond": cond, "q": qid, "sample": s, "text": r.text,
                             "numbers": check_numbers(r.text, ref),
                             "advice": advice_flags(r.text), "grade": fk_grade(r.text)})
    out = {"model": llm.model, "backend": backend, "tokens": {"in": tin, "out": tout},
           "rows": rows}
    (HERE / f"{tag}_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    b = sys.argv[1] if len(sys.argv) > 1 else "xai"
    m = sys.argv[2] if len(sys.argv) > 2 else None
    if b == "ollama":  # Lab 32: grounded, one sample, own results file
        res = run(b, m or "qwen2.5:3b-instruct", samples=1,
                  conditions=("grounded",), tag="explain_local")
    else:
        res = run(b, m)
    for r in res["rows"]:
        n = r["numbers"]
        print(r["cond"], r["q"], r["sample"], "unsupported", n["unsupported"],
              "derived", n["derived"], "advice", r["advice"], "grade", r["grade"])
    print(res["tokens"])
