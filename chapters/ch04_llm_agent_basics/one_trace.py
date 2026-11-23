"""Record one full agent-loop transcript for the book.

  python -m chapters.ch04_llm_agent_basics.one_trace            (xAI)
The recorded trace in expected_output/one_trace.json came from the
earlier hosted model of Part I and is never overwritten: a run on
another backend writes one_trace_<backend>.json. Never prints a key.
"""
import json
import os
from pathlib import Path
from levy.core.money import D
from levy.rules.ty2025 import regular_tax, FS
from levy.agents.loop import Tool, run_loop
from levy.agents.levy_v0 import FACT_SHEET_TY2025

OUT = Path(__file__).parent / "expected_output" / "one_trace.json"
TOOL = Tool(
    "tax_table",
    "Exact TY2025 federal tax from the IRS Tax Table / "
    "Tax Computation Worksheet.",
    {"type": "object",
     "properties": {"taxable_income": {"type": "number"},
                    "filing_status": {"type": "string",
                                      "enum": [s.value for s in FS]}},
     "required": ["taxable_income", "filing_status"]},
    lambda taxable_income, filing_status: {
        "tax": int(regular_tax(D(str(taxable_income)),
                               FS(filing_status)))})


def main():
    q = ("A single filer has TY2025 taxable income of $67,324. What is "
         "the tax on Form 1040 (the 'tax' line)? Reply with the "
         "whole-dollar amount only.")
    backend = os.environ.get("LEVY_BACKEND", "xai")
    r = run_loop("You are a tax assistant. Use tools for every figure.\n"
                 + FACT_SHEET_TY2025, q, [TOOL], backend=backend)
    rec = {"question": q, "answer": r.answer, "steps": r.steps,
           "tool_calls": r.tool_calls, "input_tokens": r.input_tokens,
           "output_tokens": r.output_tokens}
    out = OUT if backend == "anthropic" else OUT.with_name(
        f"one_trace_{backend}.json")
    out.write_text(json.dumps(rec, indent=1, default=str))
    print(json.dumps(rec, indent=1, default=str))


if __name__ == "__main__":
    main()
