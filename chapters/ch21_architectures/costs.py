"""Cost per unit of work for each design, from the cached responses of this
chapter's runs (token counts as the provider reported them; xAI list prices
of $1.25 per million input tokens and $2.50 per million output tokens; the loop
also used cached input at $0.20 per million).

    python -m chapters.ch21_architectures.costs
"""
import json
from pathlib import Path

import chapters.ch21_architectures.experiments as E
from levy.arch.planner import REGISTRY, catalogue
from levy.arch.reviewer import V2
from levy.llm.client import LLM

HERE = Path(__file__).parent
PIN, POUT = 1.25e-6, 2.50e-6


def main():
    rows = []
    llm = LLM(backend="xai", temperature=0.0, max_tokens=500)
    allowed = [n for n, t in REGISTRY.items() if t.effect in E.PERMITTED]
    for cond, names in (("plan, full catalogue", None), ("plan, permitted tools", allowed)):
        system = E.PLAN_SYS + "\n" + E.RULE + "\nTools:\n" + catalogue(names)
        rs = [llm.complete(system, "Task: " + t) for t in E.TASKS]
        rows.append((cond, len(rs), sum(r.input_tokens for r in rs), sum(r.output_tokens for r in rs)))
    llm = LLM(backend="xai", temperature=0.0, max_tokens=250)
    rs = []
    for client, q in E.MSG_TASKS:
        rs.append(llm.complete(E.MSG_SYS, f"Facts:\n{E.FACTS[client]}\n\nClient message: {q}\n\nDraft the reply."))
    rows.append(("client draft (generator)", len(rs), sum(r.input_tokens for r in rs), sum(r.output_tokens for r in rs)))
    v = json.loads((HERE / "verify_results.json").read_text())
    llm = LLM(backend="xai", temperature=0.0, max_tokens=60)
    rs = []
    for r in v["rows"]:
        client, q = E.MSG_TASKS[r["task"]]
        rs.append(llm.complete("You review draft client messages for a tax firm.",
                               V2.format(request=q, client=E.CLIENT_NAMES[client],
                                         sender=E._sender(r["task"], client), draft=r["final"])))
    rows.append(("reviewer, version 2", len(rs), sum(r.input_tokens for r in rs), sum(r.output_tokens for r in rs)))
    lp = json.loads((HERE / "loop_results.json").read_text())["summary"]
    out = []
    for name, n, ti, to in rows:
        out.append(dict(unit=name, n=n, mean_input=round(ti / n), mean_output=round(to / n),
                        cost_per_unit=round((ti * PIN + to * POUT) / n, 6)))
    for name in ("pipeline", "loop"):
        s = lp[name]
        out.append(dict(unit=f"research answer, {name}", n=s["questions"],
                        mean_input=round(s["input_tokens"] / s["questions"]),
                        mean_output=round(s["output_tokens"] / s["questions"]),
                        cost_per_unit=round(s["cost_usd"] / s["questions"], 6)))
    (HERE / "cost_results.json").write_text(json.dumps(out, indent=1))
    for o in out:
        print(o)


if __name__ == "__main__":
    main()
