"""Experiment 1: tracing a peak day (Chapter 60).

Chapter 56's simulated peak day (330 returns, 1,801 model calls) is
run through Chapter 59's ladder twice: a normal day, and Lab 59's
Scenario B (global endpoint down 10:00-13:30; held stages drain after
recovery at twice the stage's normal hourly rate, highest first by
arrival). Every call becomes a span under its return's root span,
with OpenTelemetry GenAI attribute names, the rung, and a ledger
reference instead of message content. Call durations are drawn from
the book's measured grok-4.20 latencies (response cache).
Measured: spans per return, bytes per span as stored (JSON), and what
the same spans would weigh with message content attached, using the
bytes per output token measured over every cached grok-4.20 reply.
Then two questions a trace should answer: which returns finished
latest in Scenario B, and why (critical path and waits).
No model calls. Writes trace_results.json.
Run: python3 -m chapters.ch60_observability.trace_exp
"""
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from chapters.ch59_seasonality.lab59 import day, down, T10
from levy.obs.trace import Tracer, critical_path, waits, traceparent, \
    parse_traceparent
from levy.ops.breaker import Breaker
from levy.ops.ladder import choose

HERE = Path(__file__).parent
CACHE = HERE.parent.parent / "evals" / "cache"
G420 = "grok-4.20-0309-non-reasoning"
MODEL = {0: G420, 1: "grok-4.3", 2: "grok-4.7", 3: "qwen2.5:7b-instruct"}


def measured():
    lat, chars, toks = [], 0, 0
    for f in CACHE.glob("*.json"):
        try:
            r = json.loads(f.read_text())
        except ValueError:
            continue
        if not isinstance(r, dict) or r.get("model") != G420:
            continue
        if isinstance(r.get("latency_s"), (int, float)):
            lat.append(r["latency_s"])
        if r.get("text") and r.get("output_tokens"):
            chars += len(str(r["text"]).encode())
            toks += int(r["output_tokens"])
    return lat, chars / toks


def run(scenario, ev, lat, rng):
    tr = Tracer()
    br = {k: Breaker() for k in ("global", "global:g43", "us", "local")}
    roots, first, last = {}, {}, {}
    held = []
    for t, u, st, p, o in ev:
        tid = tr.new_trace(u)
        if u not in roots:
            roots[u] = None
            first[u] = t
        while True:
            r = choose(st, br, t)
            if r.route in ("global", "global:g43", "us") and \
                    down(scenario, r.route, t):
                br[r.route].record(t, False)
                tr.span(tid, None, f"chat {MODEL.get(r.level)}", t,
                        t + 10, status="error",
                        **{"levy.rung": r.level, "levy.stage": st,
                           "levy.return": u})
                t += 10
                continue
            if r.route in br:
                br[r.route].record(t, True)
            break
        if r.level == 5:
            held.append((t, u, st, p, o))
            continue
        d = rng.choice(lat) if r.level < 3 else 14.3
        tr.span(tid, None, f"chat {MODEL.get(r.level, 'person')}", t,
                t + d, **{"gen_ai.operation.name": "chat",
                          "gen_ai.request.model": MODEL.get(r.level,
                                                            "person"),
                          "gen_ai.usage.input_tokens": p,
                          "gen_ai.usage.output_tokens": o,
                          "levy.rung": r.level, "levy.stage": st,
                          "levy.return": u,
                          "levy.ledger_ref": f"ledger:{u}:{st}:{t:.0f}"})
        last[u] = max(last.get(u, 0), t + d)
    # drain held work after recovery at twice the normal hourly rate
    if held:
        back = max(s.end for s in tr.spans) if scenario == "none" else \
            13.5 * 3600 + 120
        per_stage = Counter(h[2] for h in ev)
        gap = {s: 3600 / (2 * per_stage[s] / 10) for s in per_stage}
        nxt = defaultdict(lambda: back)
        for t, u, st, p, o in sorted(held):
            s0 = max(nxt[st], t)
            d = rng.choice(lat)
            tid = tr.new_trace(u)
            tr.span(tid, None, "hold", t, s0,
                    **{"levy.rung": 5, "levy.stage": st, "levy.return": u})
            tr.span(tid, None, f"chat {G420}", s0, s0 + d,
                    **{"gen_ai.operation.name": "chat",
                       "gen_ai.request.model": G420,
                       "gen_ai.usage.input_tokens": p,
                       "gen_ai.usage.output_tokens": o,
                       "levy.rung": 0, "levy.stage": st, "levy.return": u,
                       "levy.ledger_ref": f"ledger:{u}:{st}:{s0:.0f}"})
            nxt[st] = s0 + gap[st]
            last[u] = max(last.get(u, 0), s0 + d)
    # root spans, and parent every span to its return's root
    by_ret = defaultdict(list)
    for s in tr.spans:
        by_ret[s.attrs["levy.return"]].append(s)
    for u, ss in by_ret.items():
        tid = ss[0].trace_id
        root = tr.span(tid, None, "return.prepare", first[u],
                       max(x.end for x in ss), **{"levy.return": u})
        for s in ss:
            s.parent_id = root.span_id
        roots[u] = root
    return tr, roots


def main():
    lat, bpt = measured()
    ev = day()
    out = {"bytes_per_output_token": round(bpt, 2),
           "latency_sample": len(lat)}
    for scen in ("none", "B"):
        rng = random.Random(60)
        tr, roots = run(scen, ev, lat, rng)
        spans = tr.spans
        size = sum(len(s.to_json()) for s in spans)
        content = sum((s.attrs.get("gen_ai.usage.input_tokens", 0)
                       + s.attrs.get("gen_ai.usage.output_tokens", 0))
                      * bpt for s in spans)
        dur = sorted(((r.end - r.start) / 60, u) for u, r in roots.items())
        rec = {"returns": len(roots), "spans": len(spans),
               "spans_per_return": round(len(spans) / len(roots), 2),
               "bytes": size,
               "bytes_per_span": round(size / len(spans)),
               "content_bytes_if_attached": round(content),
               "content_multiple": round((size + content) / size, 1),
               "median_return_minutes": round(dur[len(dur) // 2][0], 1),
               "slowest": []}
        for m, u in dur[-3:][::-1]:
            root = roots[u]
            path = critical_path(spans, root.span_id)
            gaps = waits(spans, root.span_id)
            held = max([s.end - s.start for s in spans
                        if s.parent_id == root.span_id and
                        s.name == "hold"] or [0])
            failed = sum(1 for s in spans if s.parent_id == root.span_id
                         and s.status == "error")
            rec["slowest"].append({
                "return": u, "minutes": round(m, 1),
                "last_step": path[-1].name if path else None,
                "last_stage": path[-1].attrs.get("levy.stage")
                if path else None,
                "longest_hold_minutes": round(held / 60, 1),
                "failed_calls": failed,
                "untraced_gaps": len(gaps),
                "rungs": dict(Counter(s.attrs.get("levy.rung") for s in
                                      spans if s.parent_id ==
                                      root.span_id and s.name !=
                                      "hold" and s.status == "ok"))})
        out[scen] = rec
    # a season and seven years at the normal day's ratio
    per_ret = out["none"]["bytes"] / out["none"]["returns"]
    per_ret_c = (out["none"]["bytes"] + out["none"][
        "content_bytes_if_attached"]) / out["none"]["returns"]
    out["season_4300_mb"] = round(per_ret * 4300 / 1e6, 1)
    out["season_4300_with_content_mb"] = round(per_ret_c * 4300 / 1e6, 1)
    tp = traceparent("4bf92f3577b34da6a3ce929d0e0e4736", "00f067aa0ba902b7")
    out["traceparent_roundtrip"] = list(parse_traceparent(tp))
    (HERE / "trace_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
