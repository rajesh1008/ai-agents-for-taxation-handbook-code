"""Meter an earlier chapter's experiment from the cache (Chapter 56).

Runs the experiment module with LLM.complete wrapped so every call's
tokens are counted, and with the key loader disabled, so a cache miss
raises instead of calling the provider. The module's own results file
is restored afterwards, byte for byte. Older LLMResult records hold
prompt and completion tokens only, so the price is the uncached list
price: an upper bound for these non-reasoning calls.
Writes meter_results.json.
Run: python3 -m chapters.ch56_economics.replay_meter
"""
import json
import runpy
from pathlib import Path

import levy.llm.client as C
from levy.economics.prices import cost

HERE = Path(__file__).parent
CH = HERE.parent
JOBS = {
    "reconciliation (Ch 24, nine exceptions, 4 briefs)": (
        "chapters.ch24_bookkeeping_agents.rec_exp",
        "ch24_bookkeeping_agents"),
    "research memo (Ch 29, 2 formats x 3 drafts)": (
        "chapters.ch29_research_planning.memo_exp",
        "ch29_research_planning"),
}


def _no_key():
    raise RuntimeError("cache miss: refusing to call the provider")


def meter(module, folder):
    saved = {p: p.read_bytes() for p in (CH / folder).glob("*")
             if p.is_file()}
    calls = []
    orig = C.LLM.complete

    def wrapped(self, system, prompt, sample=0):
        r = orig(self, system, prompt, sample)
        calls.append((self.model, r.input_tokens, r.output_tokens))
        return r
    C.LLM.complete, C._load_xai_key = wrapped, _no_key
    try:
        runpy.run_module(module, run_name="__main__")
    finally:
        C.LLM.complete = orig
        for p in (CH / folder).glob("*"):
            if p.is_file() and p not in saved:
                p.unlink()
        for p, b in saved.items():
            p.write_bytes(b)
    usd = sum(cost(m, i, o) for m, i, o in calls)
    return {"calls": len(calls), "prompt": sum(c[1] for c in calls),
            "completion": sum(c[2] for c in calls), "usd_upper": usd,
            "models": sorted({c[0] for c in calls})}


def main():
    out = {k: meter(*v) for k, v in JOBS.items()}
    (HERE / "meter_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
