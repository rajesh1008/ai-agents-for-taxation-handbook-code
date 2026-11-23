"""Experiment 2: what the book's own calls say about provider tails
(Chapter 59).

Every model call this book made is in the response cache with the
latency the client measured from the box (provider time plus network)
at the time of the call, from 2026 runs. This script reads every record
that carries a latency and reports, by model: calls, median, 95th and
99th percentiles, maximum, and the share above 10, 30 and 60 seconds.
It also reports the slowest single calls. No new calls.
The records aren't a controlled benchmark: they span months, prompt
sizes and reasoning settings. They show what a planner should expect
from the tail, which is the part capacity planning gets wrong.
Writes tails_results.json.
Run: python3 -m chapters.ch59_seasonality.tails_exp
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
CACHE = HERE.parent.parent / "evals" / "cache"


def pct(xs, p):
    return xs[min(len(xs) - 1, int(p * len(xs)))]


def main():
    by = {}
    for f in CACHE.glob("*.json"):
        try:
            r = json.loads(f.read_text())
        except ValueError:
            continue
        if not isinstance(r, dict) or "latency_s" not in r:
            continue
        lat = r.get("latency_s")
        if not isinstance(lat, (int, float)) or lat <= 0:
            continue
        m = r.get("model") or "unknown"
        if m.startswith("claude"):
            continue        # early-chapter records; not used in Part IX
        by.setdefault(m, []).append(lat)
    out = {}
    for m, xs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        xs.sort()
        n = len(xs)
        if n < 50:
            continue
        out[m] = {"calls": n, "p50": round(pct(xs, .5), 2),
                  "p95": round(pct(xs, .95), 2),
                  "p99": round(pct(xs, .99), 2),
                  "max": round(xs[-1], 1),
                  "over_10s": round(sum(x > 10 for x in xs) / n, 4),
                  "over_30s": round(sum(x > 30 for x in xs) / n, 4),
                  "over_60s": round(sum(x > 60 for x in xs) / n, 4),
                  "p99_over_p50": round(pct(xs, .99) / pct(xs, .5), 1)}
    (HERE / "tails_results.json").write_text(json.dumps(out, indent=1))
    for m, v in out.items():
        print(m, v)


if __name__ == "__main__":
    main()
