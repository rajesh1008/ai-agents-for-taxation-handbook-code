"""Chapter 4, experiment 4: does a thinking budget fix the Tax Table?

Same 30 questions as experiment 2 (seed 2), same fact sheet, no tools,
but with extended thinking enabled. Results are written to
expected_output/thinking_results.json and reused on re-runs.

  python -m chapters.ch04_llm_agent_basics.thinking_lab               (xAI)
  python -m chapters.ch04_llm_agent_basics.thinking_lab --effort high

The book's printed results (thinking_results_b2048.json) were recorded
with a thinking budget on the earlier hosted model of Part I and are
printed from the file. On xAI the same questions go to a reasoning model
(grok-4.7 by default) at a reasoning effort, through levy.llm.client,
so responses are cached; results go to thinking_results_xai_<effort>.json.
The 'anthropic' path is kept only to rerun the recorded experiment.
"""
import argparse, json, random, re, time
from decimal import Decimal
from pathlib import Path
from levy.core.money import D
from levy.rules.ty2025 import regular_tax, FS
from levy.llm.client import _load_key, LLM
from levy.agents.levy_v0 import FACT_SHEET_TY2025

OUT = Path(__file__).parent / "expected_output"


def num(text):
    m = re.findall(r"-?\d[\d,]*\.?\d*", text.replace("$", ""))
    return Decimal(m[-1].replace(",", "")) if m else None


def _questions(n):
    rng = random.Random(2)
    for i in range(n):
        ti = D(rng.randrange(20000, 99999))
        yield i, ti, int(regular_tax(ti, FS.SINGLE)), (
            f"A single filer has TY2025 taxable income of ${ti:,}. "
            "What is the tax on Form 1040 (the 'tax' line)? Reply "
            "with the whole-dollar amount only.")


def run_xai(a):
    path = OUT / f"thinking_results_xai_{a.effort}.json"
    llm = LLM("xai", a.model, max_tokens=8000,
              extra={"reasoning_effort": a.effort})
    rows, tin, tout, cost = [], 0, 0, 0.0
    for i, ti, truth, q in _questions(a.n):
        r = llm.complete("You are a tax assistant.\n" + FACT_SHEET_TY2025, q)
        ans = num(r.text)
        tin += r.input_tokens
        tout += r.output_tokens + (r.reasoning_tokens or 0)
        cost += r.cost_usd or 0.0
        rows.append({"ti": int(ti), "truth": truth,
                     "ans": None if ans is None else int(ans)})
    res = {"n": a.n, "model": a.model, "effort": a.effort,
           "exact": sum(r["ans"] == r["truth"] for r in rows),
           "within_5": sum(r["ans"] is not None
                           and abs(r["ans"] - r["truth"]) <= 5 for r in rows),
           "input_tokens": tin, "output_tokens": tout,
           "cost_usd": round(cost, 4), "rows": rows}
    OUT.mkdir(exist_ok=True)
    path.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--budget", type=int, default=2048)
    ap.add_argument("--backend", default="xai")
    ap.add_argument("--model", default="grok-4.7")
    ap.add_argument("--effort", default="low", choices=["low", "medium", "high"])
    a = ap.parse_args()
    if a.backend == "xai":
        return run_xai(a)
    path = OUT / f"thinking_results_b{a.budget}.json"
    if path.exists():
        print(path.read_text())
        return
    import anthropic                     # optional; only for the recorded run
    client = anthropic.Anthropic(api_key=_load_key())
    rng = random.Random(2)
    rows, tin, tout = [], 0, 0
    for i in range(a.n):
        ti = D(rng.randrange(20000, 99999))
        truth = int(regular_tax(ti, FS.SINGLE))
        q = (f"A single filer has TY2025 taxable income of ${ti:,}. "
             "What is the tax on Form 1040 (the 'tax' line)? Reply "
             "with the whole-dollar amount only.")
        t0 = time.time()
        m = client.messages.create(
            model="claude-haiku-4-5", max_tokens=a.budget + 1000,
            thinking={"type": "enabled", "budget_tokens": a.budget},
            system="You are a tax assistant.\n" + FACT_SHEET_TY2025,
            messages=[{"role": "user", "content": q}])
        text = "".join(b.text for b in m.content if b.type == "text")
        ans = num(text)
        tin += m.usage.input_tokens
        tout += m.usage.output_tokens
        rows.append({"ti": int(ti), "truth": truth,
                     "ans": None if ans is None else int(ans),
                     "out_tokens": m.usage.output_tokens,
                     "secs": round(time.time() - t0, 1)})
    exact = sum(r["ans"] == r["truth"] for r in rows)
    within5 = sum(r["ans"] is not None and abs(r["ans"] - r["truth"]) <= 5
                  for r in rows)
    res = {"n": a.n, "budget": a.budget, "exact": exact,
           "within_5": within5, "input_tokens": tin,
           "output_tokens": tout,
           "cost_usd": round(tin / 1e6 * 1 + tout / 1e6 * 5, 4),
           "rows": rows}
    OUT.mkdir(exist_ok=True)
    path.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "rows"},
                     indent=1))


if __name__ == "__main__":
    main()
