"""A fixed retrieval pipeline against a single-agent loop, on the 48 gold
research questions of Chapter 16 (xAI grok-4.20-0309-non-reasoning, temperature 0).

  pipeline  one search with the question (BM25, top 5 structural chunks),
            then one call to answer and cite;
  loop      the model has a search_authority tool (BM25, top 3 per query) and
            may search up to five times before answering.

Both use the same retriever, prompt rules and citation scoring (a citation
counts if it hits a gold provision of Title 26, release point 119-142).

    python -m chapters.ch21_architectures.loop_vs_pipeline
"""
from __future__ import annotations

import json
from pathlib import Path

from chapters.ch16_retrieval.cite_check import cites
from levy.arch.loop import LoopTool, run_loop, xai_chat
from levy.llm.client import LLM

HERE = Path(__file__).parent
G16 = HERE.parent / "ch16_retrieval" / "gold.json"
RULES = ("You are a US tax researcher. Answer in two sentences using ONLY the passages you were given. "
         "Cite each provision you rely on in the form section N(x)(y), copied from the passage. "
         "If the passages do not answer, say so.")
PRICE_IN, PRICE_CACHED, PRICE_OUT = 1.25e-6, 0.20e-6, 2.50e-6


def _hit(c, gold):
    return any(c == g or c.startswith(g + "/") or g.startswith(c + "/") for g in gold)


def main(verbose=True):
    from chapters.ch16_retrieval.run_retrieval import build
    from levy.retrieval.bm25 import BM25
    gold = json.loads(G16.read_text())
    provs, S, _W, _P = build(with_pubs=False)
    bm = BM25([c.text for c in S])

    def passages(q, k):
        return [f"[{S[i].id}] {S[i].text[:1200]}" for i, _ in bm.search(q, k)]

    llm = LLM(backend="xai", temperature=0.0, max_tokens=300)
    chat = xai_chat(max_tokens=300, conv_id="ashgrove-ch21-loop")
    tool = LoopTool("search_authority", "Search the Internal Revenue Code (Title 26). Returns the top 3 passages.",
                    {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
                    lambda query: {"passages": passages(query, 3)})
    rows = []
    for g in gold:
        ctx = "\n\n".join(passages(g["q"], 5))
        p = llm.complete(RULES, f"Passages:\n{ctx}\n\nQuestion: {g['q']}")
        lr = run_loop(RULES + " Use the search_authority tool (at most five searches) before answering.",
                      "Question: " + g["q"], [tool], chat, max_steps=6)
        row = dict(id=g["id"], gold=g["gold"])
        for name, ans, calls, tin, tcached, tout in (
                ("pipeline", p.text, 1, p.input_tokens, 0, p.output_tokens),
                ("loop", lr.answer, lr.steps, lr.input_tokens, lr.cached_tokens, lr.output_tokens)):
            cs = cites(ans)
            row[name] = dict(answer=ans, cites=cs, gold_hits=sum(_hit(c, g["gold"]) for c in cs),
                             any_gold=any(_hit(c, g["gold"]) for c in cs), calls=calls,
                             input_tokens=tin, cached_tokens=tcached, output_tokens=tout,
                             cost=round((tin - tcached) * PRICE_IN + tcached * PRICE_CACHED + tout * PRICE_OUT, 6))
        row["loop"]["searches"] = [c["args"].get("query") for c in lr.calls]
        row["loop"]["budget_hit"] = lr.stopped_by_budget
        rows.append(row)
        if verbose:
            print(g["id"], row["pipeline"]["any_gold"], row["loop"]["any_gold"], len(lr.calls), flush=True)
    summary = {}
    for name in ("pipeline", "loop"):
        rs = [r[name] for r in rows]
        summary[name] = dict(
            questions=len(rs), with_gold=sum(r["any_gold"] for r in rs),
            citations=sum(len(r["cites"]) for r in rs), gold_citations=sum(r["gold_hits"] for r in rs),
            no_citation=sum(not r["cites"] for r in rs), model_calls=sum(r["calls"] for r in rs),
            input_tokens=sum(r["input_tokens"] for r in rs), cached_tokens=sum(r["cached_tokens"] for r in rs),
            output_tokens=sum(r["output_tokens"] for r in rs), cost_usd=round(sum(r["cost"] for r in rs), 4))
    summary["loop"]["searches"] = sum(len(r["loop"]["searches"]) for r in rows)
    summary["loop"]["budget_hit"] = sum(r["loop"]["budget_hit"] for r in rows)
    out = dict(model="grok-4.20-0309-non-reasoning", summary=summary, rows=rows)
    (HERE / "loop_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(summary, indent=1))
    return out


if __name__ == "__main__":
    main()
