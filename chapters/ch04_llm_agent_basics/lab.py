"""Chapter 4 lab: three small experiments on why models fumble tax arithmetic and what a tool changes.

  python -m chapters.ch04_llm_agent_basics.lab --n 30            (xAI, default)
  python -m chapters.ch04_llm_agent_basics.lab --backend ollama --model qwen3:1.7b
The book's printed results (expected_output/lab_results.json) were recorded
on the earlier hosted model of Part I; runs on other backends are written
to lab_results_<backend>.json so the record is never overwritten.
Exp 1  adding W-2 amounts in the forward pass: plain digits vs comma-grouped digits
Exp 2  'use the Tax Table' from memory+fact sheet, number only
Exp 3  the same question with a tax_table tool inside the agent loop
Results are cached under evals/cache so re-runs cost nothing."""
import argparse, json, random, re
from decimal import Decimal
from pathlib import Path
from levy.llm.client import LLM
from levy.core.money import D
from levy.rules.ty2025 import regular_tax, rate_schedule_tax, FS
from levy.core.money import whole_dollars
from levy.agents.loop import Tool, run_loop
from levy.agents.levy_v0 import FACT_SHEET_TY2025

OUT = Path(__file__).parent / "expected_output"


def num(text):
    m = re.findall(r"-?\d[\d,]*\.?\d*", text.replace("$", ""))
    return Decimal(m[-1].replace(",", "")) if m else None


def exp1(llm, n, rng):
    plain = comma = 0
    for i in range(n):
        xs = [Decimal(rng.randrange(1500000, 9999999)) / 100 for _ in range(6)]
        truth = sum(xs)
        p1 = "Add these amounts. Reply with the total only, no words.\n" + "\n".join(f"{x:.2f}" for x in xs)
        p2 = "Add these amounts. Reply with the total only, no words.\n" + "\n".join(f"{x:,.2f}" for x in xs)
        plain += num(llm.complete("You are a calculator.", p1, sample=i).text) == truth
        comma += num(llm.complete("You are a calculator.", p2, sample=i).text) == truth
    return {"n": n, "plain_exact": plain, "comma_exact": comma}


def exp2_3(llm, n, rng, use_tool, backend="xai", model=None):
    exact = schedule_like = 0
    rows = []
    tool = Tool("tax_table", "Exact TY2025 federal tax from the IRS Tax Table / Tax Computation Worksheet.",
                {"type": "object", "properties": {"taxable_income": {"type": "number"},
                 "filing_status": {"type": "string", "enum": [s.value for s in FS]}},
                 "required": ["taxable_income", "filing_status"]},
                lambda taxable_income, filing_status: {"tax": int(regular_tax(D(str(taxable_income)), FS(filing_status)))})
    for i in range(n):
        ti = D(rng.randrange(20000, 99999))
        q = (f"A single filer has TY2025 taxable income of ${ti:,}. What is the tax on Form 1040 "
             f"(the 'tax' line)? Reply with the whole-dollar amount only.")
        truth = int(regular_tax(ti, FS.SINGLE))
        sched = int(whole_dollars(rate_schedule_tax(ti, FS.SINGLE)))
        if use_tool:
            r = run_loop("You are a tax assistant. Use tools for every figure.\n" + FACT_SHEET_TY2025, q, [tool],
                         backend=backend, model=model)
            ans = num(r.answer)
            rows.append({"ti": int(ti), "truth": truth, "ans": None if ans is None else int(ans), "steps": r.steps,
                         "calls": len(r.tool_calls), "tok": r.input_tokens + r.output_tokens})
        else:
            ans = num(llm.complete("You are a tax assistant.\n" + FACT_SHEET_TY2025, q, sample=i).text)
            rows.append({"ti": int(ti), "truth": truth, "schedule": sched, "ans": None if ans is None else int(ans)})
        exact += ans is not None and int(ans) == truth
        schedule_like += ans is not None and int(ans) == sched and sched != truth
    return {"n": n, "exact": exact, "answered_with_rate_schedule": schedule_like, "rows": rows}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=30); ap.add_argument("--skip-tool", action="store_true")
    ap.add_argument("--backend", default="xai"); ap.add_argument("--model", default=None)
    a = ap.parse_args()
    llm = LLM(a.backend, a.model, max_tokens=300)
    res = {"exp1_addition": exp1(llm, a.n, random.Random(1)),
           "exp2_table_no_tool": exp2_3(llm, a.n, random.Random(2), False)}
    if not a.skip_tool:
        res["exp3_table_with_tool"] = exp2_3(llm, a.n, random.Random(2), True, a.backend, a.model)
    OUT.mkdir(exist_ok=True)
    name = "lab_results.json" if a.backend in ("anthropic", "replay") and not a.skip_tool else f"lab_results_{a.backend}.json"
    (OUT / name).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "rows"} for k, v in res.items()}, indent=1))


if __name__ == "__main__":
    main()
