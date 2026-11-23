"""Experiment 2b: choosing a timeout (Chapter 59).

For each candidate timeout, simulate 1,000 copies of Chapter 56's peak
day (1,801 calls at their simulated times) with each call's latency
drawn at random from the book's own measured latencies for the model
(the response cache, as Experiment 2). A call slower than the timeout
is abandoned and counts as a failure for a breaker with Lab 59's
settings (5 failures in 60 s). Reports, per timeout: calls abandoned a
day, the share of days on which the breaker opens with no outage at
all (a false trip), and the waiting saved by abandoning slow calls.
Draws are independent, which ignores the clustering of slow calls in
real traffic, so false trips are understated.
No model calls. Writes timeout_results.json.
Run: python3 -m chapters.ch59_seasonality.timeout_exp
"""
import json
import random
from pathlib import Path

from chapters.ch59_seasonality.lab59 import day
from levy.ops.breaker import Breaker

HERE = Path(__file__).parent
CACHE = HERE.parent.parent / "evals" / "cache"
MODELS = {"grok-4.20-0309-non-reasoning": (5, 10, 15, 30, 60),
          "grok-4.3": (10, 15, 30, 60)}


def latencies(model):
    xs = []
    for f in CACHE.glob("*.json"):
        try:
            r = json.loads(f.read_text())
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("model") == model:
            lat = r.get("latency_s")
            if isinstance(lat, (int, float)) and lat > 0:
                xs.append(lat)
    return xs


def main():
    times = [e[0] for e in day()]
    out = {}
    for model, outs in MODELS.items():
        xs = latencies(model)
        rng = random.Random(59)
        res = {}
        for T in outs:
            ab = trips = 0
            saved = 0.0
            days = 1000
            for _ in range(days):
                b = Breaker()
                tripped = False
                for t in times:
                    lat = rng.choice(xs)
                    if lat > T:
                        ab += 1
                        saved += lat - T
                        b.record(t, False)
                        tripped |= b.state == "open"
                    else:
                        b.record(t, True)
                trips += tripped
            res[T] = {"abandoned_per_day": round(ab / days, 2),
                      "false_trip_days": round(trips / days, 3),
                      "wait_saved_min_per_day": round(saved / days / 60,
                                                      1)}
        out[model] = {"calls_in_sample": len(xs), "timeouts": res}
    (HERE / "timeout_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
