"""Chapter 19 experiment: direct answers vs parse-then-solve, priced in penalties.

Hosted model: xAI's grok-4.20-0309-non-reasoning (temperature 0) through the
OpenAI-compatible API (LEVY_BACKEND=xai). An earlier, unfinished pass used qwen3
1.7B locally (LEVY_BACKEND=llamacpp). Responses are cached under evals/cache,
so a rerun costs nothing and reproduces the table.

    python -m chapters.ch19_neurosymbolic.experiment [n]
"""
from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path

from levy.llm.client import LLM
from levy.neurosym.cases import make_cases
from levy.neurosym.cost import tally
from levy.neurosym.direct import direct_answer
from levy.neurosym.parse import parsed_answer
from levy.neurosym.policy import agree

HERE = Path(__file__).parent
import os
BACKEND = os.environ.get("LEVY_BACKEND", "xai")
MODEL = os.environ.get("XAI_MODEL", "grok-4.20-0309-non-reasoning") if BACKEND == "xai" else "qwen3-1.7b-q4_k_m"


def run(n=24, verbose=True):
    cases = make_cases(n)
    llm_direct = LLM(backend=BACKEND, model=MODEL, temperature=0.0, max_tokens=450)
    llm_parse = LLM(backend=BACKEND, model=MODEL, temperature=0.0, max_tokens=300)
    rows = []
    for c in cases:
        d0 = direct_answer(llm_direct, c.text, 0)
        d1 = direct_answer(llm_direct, c.text, 1)
        p0, why0, f0 = parsed_answer(llm_parse, c.text, 0)
        p1, why1, f1 = parsed_answer(llm_parse, c.text, 1)
        wrong_facts = sorted(k for k in c.facts if f0 is not None and f0[k] != c.facts[k])
        row = dict(id=c.id, answer=str(c.answer), d0=str(d0) if d0 is not None else None,
                   d1=str(d1) if d1 is not None else None,
                   p0=str(p0) if p0 is not None else None, p0_why=why0,
                   p1=str(p1) if p1 is not None else None, p1_why=why1,
                   p0_wrong_facts=wrong_facts)
        rows.append(row)
        if verbose:
            print(c.id, c.answer, "D", d0, d1, "P", p0, p1, why0 if p0 is None else "", wrong_facts, flush=True)
    dec = lambda x: Decimal(x) if x is not None else None
    methods = {
        "Direct": [(Decimal(r["answer"]), dec(r["d0"])) for r in rows],
        "Parsed": [(Decimal(r["answer"]), dec(r["p0"])) for r in rows],
        "Parsed + Parsed": [(Decimal(r["answer"]), agree(dec(r["p0"]), dec(r["p1"]))) for r in rows],
        "Direct + Direct": [(Decimal(r["answer"]), agree(dec(r["d0"]), dec(r["d1"]))) for r in rows],
        "Direct + Parsed": [(Decimal(r["answer"]), agree(dec(r["d0"]), dec(r["p0"]))) for r in rows],
        "Always abstain": [(Decimal(r["answer"]), None) for r in rows],
        "Always $0": [(Decimal(r["answer"]), Decimal(0)) for r in rows],
    }
    summary = {}
    for name, pairs in methods.items():
        t = tally(pairs)
        summary[name] = dict(correct=t.correct, incorrect=t.incorrect,
                             abstained=t.abstained, break_even=str(t.break_even))
        if verbose:
            print(f"{name:18} correct {t.correct:3} incorrect {t.incorrect:3} "
                  f"abstain {t.abstained:3}  break-even ${t.break_even}")
    out = dict(model=MODEL, backend=BACKEND, n=len(rows),
               rows=rows, summary=summary)
    (HERE / "experiment_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 24)
