"""Experiment 2: the model does tax arithmetic, three ways.

24 cases from 2027 taxable income (single, MFJ, HoH; six with
qualified dividends). Each case is asked in three formats, with the
2027 brackets in the packet, two samples each at temperature 0.7:

- answer_first: bold amount first, then the working;
- work_first: working first, then a final line 'TAX: $X';
- tool: no arithmetic; the model returns a tool call as JSON and the
  engine computes.

Gold from the engine (Tax Table midpoint below $100,000).

    python -m chapters.ch35_arithmetic.arith_exp
"""
import json
import random
import re
from pathlib import Path

from levy.arith import tools
from levy.core.money import D
from levy.llm.client import LLM

HERE = Path(__file__).resolve().parent
YEAR = 2027
NAMES = {"single": "single", "mfj": "married filing jointly",
         "hoh": "head of household"}


def cases(seed=35):
    rng = random.Random(seed)
    out = []
    for i in range(24):
        status = ("single", "mfj", "hoh")[i % 3]
        if i < 9:
            ti = rng.randint(2_000, 99_999)
        else:
            ti = rng.randint(100_000, 700_000)
        qd = 0
        if i >= 18:
            qd = rng.randint(5, 60) * 1000
            ti = max(ti, qd + 20_000)
        args = {"year": YEAR, "status": status, "taxable_income": str(ti)}
        name = "tax_from_table"
        if qd:
            name = "qdcg_worksheet"
            args.update(qualified_dividends=str(qd), net_capital_gain="0")
        out.append({"id": f"A{i + 1:02d}", "tool": name, "args": args,
                    "gold": str(tools.call(name, args))})
    return out


def _p(key):
    v = tools.YEARS[YEAR][key]
    return getattr(v, "value", v)


def packet(case):
    st = case["args"]["status"]
    rows, lo = [], 0
    for top, rate in _p("brackets")[st]:
        top_s = "" if top > 10 ** 12 else f" to ${top:,}"
        rows.append(f"{int(rate * 100)}% on income over ${lo:,}{top_s}")
        lo = top
    text = (f"2027 tax rate schedule, {NAMES[st]} (Rev. Proc. 2026-35):\n"
            + "\n".join(rows) +
            "\nIf taxable income is under $100,000, the Tax Table applies:"
            " find the $50 row that contains the income and compute the "
            "tax on the midpoint of that row, rounded to whole dollars.")
    if case["tool"] == "qdcg_worksheet":
        z, f = _p("cg")[st]
        text += (f"\nQualified dividends are taxed at 0% to the extent "
                 f"taxable income is at or below ${z:,}, 15% up to "
                 f"${f:,} and 20% above, stacked on top of the ordinary "
                 f"income; the rest of taxable income uses the schedule.")
    return text


def question(case):
    a = case["args"]
    q = (f"For tax year 2027, a taxpayer filing {NAMES[a['status']]} has "
         f"taxable income of ${int(a['taxable_income']):,}")
    if case["tool"] == "qdcg_worksheet":
        q += (f", of which ${int(a['qualified_dividends']):,} is "
              f"qualified dividends")
    return q + ". What is the regular income tax on Form 1040, line 16?"


FORMATS = {
    "answer_first": "Give the tax as a bold dollar amount on the first "
                    "line, then show your working.",
    "work_first": "Show your working step by step. End with a final line "
                  "exactly in the form 'TAX: $X'.",
    "tool": "Do not do any arithmetic. Reply with JSON only, choosing "
            "one tool: " + json.dumps(tools.SCHEMAS_V1) + ' as {"tool": '
            '"...", "args": {...}}. Send amounts as strings of digits.',
    "tool_v2": "Do not do any arithmetic. Reply with JSON only, choosing "
               "one tool: " + json.dumps(tools.SCHEMAS, default=str)
               + ' as {"tool": "...", "args": {...}}.',
}
SYSTEM = "You compute US federal income tax for an accounting firm."


def run(samples=2):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=900)
    rows, tin, tout = [], 0, 0
    for c in cases():
        for fmt, instr in FORMATS.items():
            p = f"{packet(c)}\n\n{question(c)}\n\n{instr}"
            for s in range(samples):
                r = llm.complete(SYSTEM, p, sample=s)
                tin += r.input_tokens or 0
                tout += r.output_tokens or 0
                rows.append({"id": c["id"], "fmt": fmt, "sample": s,
                             "text": r.text})
    out = {"model": llm.model, "tokens": {"in": tin, "out": tout},
           "cases": cases(), "rows": rows}
    (HERE / "arith_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    d = run()
    print(d["tokens"], len(d["rows"]))
