"""Chapter 19, Wednesday: the parser with two retrieved exemplars.

Exemplars come from a separate pool (make_cases(16, seed=7)), never from the
test cases. Same local model and settings as experiment.py; cached.

    python -m chapters.ch19_neurosymbolic.exemplar_run
"""
from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from levy.llm.client import LLM
from levy.neurosym.cases import make_cases
from levy.neurosym.cost import tally
from levy.neurosym.exemplars import fewshot_block
from levy.neurosym.parse import parsed_answer
from levy.neurosym.policy import agree

HERE = Path(__file__).parent
import os
BACKEND = os.environ.get("LEVY_BACKEND", "xai")
MODEL = os.environ.get("XAI_MODEL", "grok-4.20-0309-non-reasoning") if BACKEND == "xai" else "qwen3-1.7b-q4_k_m"


def run(n=24, verbose=True):
    cases, pool = make_cases(n), make_cases(16, seed=7)
    llm = LLM(backend=BACKEND, model=MODEL, temperature=0.0, max_tokens=300)
    base = json.loads((HERE / "experiment_results.json").read_text())["rows"]
    rows = []
    for c, b in zip(cases, base):
        f, why, facts = parsed_answer(llm, c.text, 0, fewshot_block(c.text, pool, 2))
        wrong = sorted(k for k in c.facts if facts is not None and facts[k] != c.facts[k])
        rows.append(dict(id=c.id, answer=str(c.answer), fewshot=str(f) if f is not None else None,
                         why=why, wrong_facts=wrong, p0=b["p0"], d0=b["d0"]))
        if verbose:
            print(c.id, c.answer, "F", f, why if f is None else "", wrong, flush=True)
    dec = lambda x: Decimal(x) if x is not None else None
    methods = {
        "Few-shot parsed": [(Decimal(r["answer"]), dec(r["fewshot"])) for r in rows],
        "Few-shot + Parsed": [(Decimal(r["answer"]), agree(dec(r["fewshot"]), dec(r["p0"]))) for r in rows],
        "Few-shot + Direct": [(Decimal(r["answer"]), agree(dec(r["fewshot"]), dec(r["d0"]))) for r in rows],
    }
    summary = {}
    for name, pairs in methods.items():
        t = tally(pairs)
        summary[name] = dict(correct=t.correct, incorrect=t.incorrect,
                             abstained=t.abstained, break_even=str(t.break_even))
        if verbose:
            print(f"{name:18} correct {t.correct:3} incorrect {t.incorrect:3} "
                  f"abstain {t.abstained:3}  break-even ${t.break_even}")
    (HERE / "exemplar_results.json").write_text(json.dumps(
        dict(model=MODEL, note="exemplars from a separate pool", backend=BACKEND, rows=rows,
             summary=summary), indent=1))
    return summary


if __name__ == "__main__":
    run()
