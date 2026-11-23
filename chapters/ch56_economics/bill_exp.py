"""Experiment 1: the book's own bill (Chapter 56).

Reads every cached xAI response in code/evals/cache. Two formats exist:
- raw API responses (written by levy/llm/xai_tools.py from Chapter 38
  on), which keep the provider's full usage block: prompt tokens,
  cached prompt tokens, completion tokens, reasoning tokens and
  cost_in_usd_ticks;
- LLMResult records (levy/llm/client.py), which kept only prompt and
  completion tokens until this chapter.
For raw responses we price each call three ways and compare with the
provider's own cost:
  naive    prompt x input rate + completion x output rate
  cached   as naive, cached prompt tokens at the cached rate
  full     as cached, plus reasoning tokens at the output rate
LLMResult records written from this chapter on carry the same fields
and are counted with the raw responses. For older LLMResult records only the naive price can be computed; it is an
upper bound for non-reasoning calls (cache discount unknown) and a lower
bound for grok-4.3 (reasoning unrecorded).
No model calls. Writes bill_results.json.
Run: python3 -m chapters.ch56_economics.bill_exp
"""
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

from levy.economics.prices import PRICES, LONG_CONTEXT
from levy.llm.client import CACHE_DIR

HERE = Path(__file__).parent
TICK = 1e-10  # USD per tick; checked below against the token prices


def price(model, p, c, o, r):
    pr = PRICES[model]
    naive = (p * pr.inp + o * pr.out) / 1e6
    cached = ((p - c) * pr.inp + c * pr.cached + o * pr.out) / 1e6
    full = cached + r * pr.out / 1e6
    return naive, cached, full


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def main():
    raw = defaultdict(lambda: defaultdict(float))
    rec = defaultdict(lambda: defaultdict(float))
    per_call = defaultdict(list)
    lat = defaultdict(list)
    others = defaultdict(int)
    exact = defaultdict(int)
    long_calls = 0
    for f in CACHE_DIR.glob("*.json"):
        try:
            d = json.loads(f.read_text())
        except ValueError:
            continue
        m = d.get("model")
        if m not in PRICES:
            others[m] += 1
            continue
        if d.get("cost_usd") is not None:   # LLMResult from Ch 56 on
            d = {"usage": {
                "prompt_tokens": d["input_tokens"],
                "prompt_tokens_details": {"cached_tokens":
                                          d.get("cached_tokens", 0)},
                "completion_tokens": d["output_tokens"],
                "completion_tokens_details": {"reasoning_tokens":
                                              d.get("reasoning_tokens", 0)},
                "cost_in_usd_ticks": round(d["cost_usd"] / TICK)}}
        if "usage" in d:
            u = d["usage"]
            p = u.get("prompt_tokens", 0)
            c = (u.get("prompt_tokens_details") or {}).get(
                "cached_tokens", 0)
            o = u.get("completion_tokens", 0)
            r = (u.get("completion_tokens_details") or {}).get(
                "reasoning_tokens", 0)
            naive, cached, full = price(m, p, c, o, r)
            prov = u.get("cost_in_usd_ticks", 0) * TICK
            a = raw[m]
            for k, v in (("calls", 1), ("prompt", p), ("cached", c),
                         ("completion", o), ("reasoning", r),
                         ("naive", naive), ("cache_priced", cached),
                         ("full", full), ("provider", prov)):
                a[k] += v
            exact[m] += abs(full - prov) < 1e-9
            per_call[m].append(prov)
            long_calls += p >= LONG_CONTEXT
        else:
            p, o = d.get("input_tokens", 0), d.get("output_tokens", 0)
            naive, _, _ = price(m, p, 0, o, 0)
            a = rec[m]
            for k, v in (("calls", 1), ("prompt", p), ("completion", o),
                         ("naive", naive)):
                a[k] += v
            if d.get("latency_s"):
                lat[m].append(d["latency_s"])
    out = {"raw": {m: dict(v) for m, v in raw.items()},
           "records": {m: dict(v) for m, v in rec.items()},
           "exact_matches": dict(exact), "long_context_calls": long_calls,
           "other_models": dict(others)}
    out["per_call"] = {m: {"median": st.median(v), "p90": pct(v, .9),
                           "p99": pct(v, .99), "max": max(v)}
                       for m, v in per_call.items()}
    out["latency"] = {m: {"n": len(v), "p50": pct(v, .5),
                          "p95": pct(v, .95)} for m, v in lat.items()}
    for m, a in out["raw"].items():
        a["cached_share"] = a["cached"] / a["prompt"]
        a["reasoning_per_visible"] = (a["reasoning"] / a["completion"]
                                      if a["completion"] else 0)
        a["cache_saving"] = 1 - a["cache_priced"] / a["naive"]
        a["understated_without_reasoning"] = (
            1 - a["cache_priced"] / a["full"])
    (HERE / "bill_results.json").write_text(json.dumps(out, indent=1))
    for m, a in out["raw"].items():
        print(m, int(a["calls"]), "provider $%.2f naive $%.2f" % (
            a["provider"], a["naive"]), "cached %.0f%%" % (
            100 * a["cached_share"]), "exact", exact[m])
    for m, a in out["records"].items():
        print("record", m, int(a["calls"]), "naive $%.2f" % a["naive"])
    print(out["per_call"], out["latency"], out["other_models"])


if __name__ == "__main__":
    main()
