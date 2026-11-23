"""Experiment 3: re-validating a model change (Chapter 57).

The incumbent for extraction and letters is grok-4.20-0309-non-reasoning.
The candidates are the provider's newer models, read on the provider's
model list on 22 November 2026:
  grok-4.7 at its default reasoning effort (high)
  grok-4.7 with reasoning_effort "low"
  grok-4.3 with reasoning_effort "none", and "low" (the effort the
  provider applied when it redirected retired slugs in May 2026)
  grok-4.7 "low" on the US regional endpoint (us.api.x.ai), which the
  provider documents as guaranteeing US processing at 10% more
Gold sets: Chapter 56's 72 extraction documents, and Chapter 56's 24
cover letters with the fix (the tax year now in the prompt). The gates
are levy/gateway/revalidate.py's: non-inferior accuracy (margin 2
points), no new silent errors, cost at most twice and 95th-percentile
latency at most three times the incumbent's.
Cached; the US runs carry the tag 'us' in the cache key. Writes
change_results.json.
Run: python3 -m chapters.ch57_model_strategy.change_exp
"""
import json
import os
import re
from collections import defaultdict
from pathlib import Path

from chapters.ch56_economics.docs import build
from chapters.ch56_economics.extract import (SYSTEM, check, correct,
                                             prompt, read_json, schema)
from chapters.ch56_economics.stage_exp import LETTER_SYS, facts
from levy.gateway.revalidate import compare
from levy.llm.client import LLM

HERE = Path(__file__).parent
G420 = "grok-4.20-0309-non-reasoning"
ARMS = {
    "grok-4.20 (incumbent)": (G420, None, False),
    "grok-4.7 high": ("grok-4.7", None, False),
    "grok-4.7 low": ("grok-4.7", {"reasoning_effort": "low"}, False),
    "grok-4.3 none": ("grok-4.3", {"reasoning_effort": "none"}, False),
    "grok-4.3 low": ("grok-4.3", {"reasoning_effort": "low"}, False),
    "grok-4.7 low, US endpoint": ("grok-4.7", {"reasoning_effort": "low"},
                                  True),
}
US_URL = "https://us.api.x.ai/v1"


def call(model, extra, us, system, user, rf=None, max_tokens=300):
    llm = LLM(backend="xai", model=model, temperature=0.0,
              max_tokens=max_tokens, response_format=rf, extra=extra)
    if not us:
        return llm.complete(system, user)
    old = os.environ.get("XAI_URL")
    os.environ["XAI_URL"] = US_URL
    try:
        return llm.complete(system, user, sample="us")
    finally:
        if old is None:
            os.environ.pop("XAI_URL", None)
        else:
            os.environ["XAI_URL"] = old


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def extraction(docs):
    out = {}
    for name, (model, extra, us) in ARMS.items():
        rows = []
        for d in docs:
            r = call(model, extra, us, SYSTEM, prompt(d),
                     rf=schema(d["kind"]), max_tokens=2000)
            ans = read_json(r.text)
            rows.append({"right": correct(d, ans),
                         "ok": check(d["kind"], ans), "r": r})
        out[name] = rows
    return out


def letters(docs):
    by_h = defaultdict(list)
    for d in docs:
        by_h[d["household"]].append(d)
    out = {}
    for name in ("grok-4.20 (incumbent)", "grok-4.7 low"):
        model, extra, us = ARMS[name]
        rows = []
        for h, hd in sorted(by_h.items()):
            r = call(model, extra, us, LETTER_SYS,
                     f"Client household {h}\nTax year: 2025\n"
                     f"Documents received:\n{facts(hd)}", max_tokens=2000)
            years = set(re.findall(r"\b20\d\d\b", r.text))
            inc = [d for d in hd if d.get("incomplete")]
            asks = True
            if inc:
                word = "withh" if inc[0]["kind"] == "W-2" else "qualified"
                asks = word in r.text.lower()
            rows.append({"right": years == {"2025"} and asks, "r": r,
                         "years": sorted(years),
                         "words": len(r.text.split())})
        out[name] = rows
    return out


def stats(rows):
    rs = [x["r"] for x in rows]
    return {"right": sum(x["right"] for x in rows), "n": len(rows),
            "silent": sum(x.get("ok", False) and not x["right"]
                          for x in rows),
            "usd": sum(r.cost_usd or 0 for r in rs),
            "reasoning": sum(r.reasoning_tokens for r in rs),
            "output": sum(r.output_tokens for r in rs),
            "models_reported": sorted({r.model for r in rs}),
            "p50_s": pct([r.latency_s for r in rs], .5),
            "p95_s": pct([r.latency_s for r in rs], .95)}


def gate(rows, inc_rows):
    a = {i: [x["right"]] for i, x in enumerate(inc_rows)}
    b = {i: [x["right"]] for i, x in enumerate(rows)}
    si, sc = stats(inc_rows), stats(rows)
    return compare(a, b, inc_cost=si["usd"], cand_cost=sc["usd"],
                   inc_p95=si["p95_s"], cand_p95=sc["p95_s"],
                   inc_silent=si["silent"], cand_silent=sc["silent"])


def main():
    docs = build()
    ex, lt = extraction(docs), letters(docs)
    out = {"extraction": {}, "letters": {}}
    inc = ex["grok-4.20 (incumbent)"]
    for name, rows in ex.items():
        out["extraction"][name] = {**stats(rows), "gate": gate(rows, inc)}
    inc = lt["grok-4.20 (incumbent)"]
    for name, rows in lt.items():
        out["letters"][name] = {**stats(rows), "gate": gate(rows, inc),
                                "years": sorted({y for x in rows
                                                 for y in x["years"]}),
                                "mean_words": sum(x["words"] for x in rows)
                                / len(rows)}
    (HERE / "change_results.json").write_text(json.dumps(out, indent=1))
    for part in out:
        for k, v in out[part].items():
            print(part, k, {a: b for a, b in v.items() if a != "gate"},
                  v["gate"]["gates"], round(v["gate"]["diff"]["lo"], 3))


if __name__ == "__main__":
    main()
