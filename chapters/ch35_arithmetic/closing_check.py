"""The closing scene of Chapter 35, run for real: Chapter 34's P09
case through the tool_v2 format, the engine and the gate.

    python -m chapters.ch35_arithmetic.closing_check
"""
import json
import re

from levy.arith import tools
from levy.arith.gate import gate
from levy.llm.client import LLM

from .arith_exp import FORMATS, SYSTEM, packet, question

CASE = {"id": "P09", "tool": "tax_from_table",
        "args": {"year": 2027, "status": "mfj",
                 "taxable_income": "187450"}}


def run():
    p = f"{packet(CASE)}\n\n{question(CASE)}\n\n{FORMATS['tool_v2']}"
    r = LLM(backend="xai", temperature=0.7, max_tokens=300).complete(
        SYSTEM, p)
    call = json.loads(re.search(r"\{.*\}", r.text, re.S).group(0))
    got = tools.call(call["tool"], call["args"])
    old = gate("**$32,783**", got, where="headline")
    return {"text": r.text, "result": str(got), "old_headline": old.reasons,
            "tokens": [r.input_tokens, r.output_tokens]}


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
