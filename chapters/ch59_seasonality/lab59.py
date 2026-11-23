"""Lab 59: surviving a provider outage on 14 April (Chapter 59).

Chapter 56's simulated peak day (330 returns, 08:00 to 18:00, the
measured calls per return) without its faulty release, run through the
degradation ladder (levy/ops/ladder.py) with a circuit breaker per
route (levy/ops/breaker.py: open after 5 failures in 60 s, probe after
120 s). A fake provider fails by scenario:
  A  grok-4.20 returns errors 10:00-12:00; grok-4.3 and other routes up
  B  the global endpoint is down 10:00-13:30 (all models on it); the
     US endpoint and the box are up
  C  the whole provider is down from 10:00 for the rest of the day
A failed call costs 10 seconds before it errors (illustrative). Per
call cost of each rung comes from Experiment 3 of Chapter 57 (per
extraction document); the local model's throughput from Chapter 57's
Experiment 2 (72 documents in 1,027 s on the box's CPU). People's
minutes are Ashgrove's planning figures (ILLUSTRATIVE): 6 to key a
document (Chapter 56), 3 to confirm a local proposal.
Writes lab59_results.json.
Run: python3 -m chapters.ch59_seasonality.lab59
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

from chapters.ch56_economics import budget_exp as B
from levy.ops.breaker import Breaker
from levy.ops.ladder import HOLD, choose

HERE = Path(__file__).parent
CH57 = HERE.parent / "ch57_model_strategy"
T10, T12, T1330 = 10 * 3600, 12 * 3600, 13.5 * 3600
FAIL_S = 10.0
KEY_MIN, CONFIRM_MIN = 6.0, 3.0
LOCAL_S = 1027 / 72          # seconds a document on the box


def down(scenario, route, t):
    if scenario == "A":
        return route == "global" and T10 <= t < T12
    if scenario == "B":
        return route in ("global", "global:g43") and T10 <= t < T1330
    if scenario == "C":
        return route in ("global", "global:g43", "us") and t >= T10
    return False


def day():
    saved = B.BUG
    B.BUG = 10 ** 9
    ev, _ = B.events()
    B.BUG = saved
    return ev


def run(scenario, ev, doc_cost):
    br = {k: Breaker() for k in ("global", "global:g43", "us", "local")}
    by = defaultdict(Counter)
    failed = Counter()
    wasted_s = 0.0
    local_free = 0.0
    local_over = 0
    usd = 0.0
    people_min = 0.0
    last_fail = {}
    for t, unit, stage, p, o in ev:
        while True:
            r = choose(stage, br, t)
            if r.route in ("global", "global:g43", "us"):
                if down(scenario, r.route, t):
                    br[r.route].record(t, False)
                    failed[r.route] += 1
                    wasted_s += FAIL_S
                    last_fail[r.route] = t
                    continue
                br[r.route].record(t, True)
            break
        by[stage][r.level] += 1
        if stage == "extract":
            if r.level <= 2:
                usd += doc_cost[r.level]
            elif r.level == 3:
                start = max(t, local_free)
                if start - t > 3600:      # queue over an hour: key it
                    local_over += 1
                    by[stage][3] -= 1
                    by[stage][4] += 1
                    people_min += KEY_MIN
                else:
                    local_free = start + LOCAL_S
                    people_min += CONFIRM_MIN
            else:
                people_min += KEY_MIN
    opened = {k: next((round((tt - T10) / 60, 1) for tt, a, b in v.log
                       if b == "open"), None) for k, v in br.items()}
    first_back = {}
    for k, v in br.items():
        closes = [tt for tt, a, b in v.log if b == "closed"]
        if closes:
            first_back[k] = round(closes[-1] / 3600, 2)
    return {"by_stage": {s: dict(sorted(c.items())) for s, c in by.items()},
            "failed_calls": dict(failed), "wasted_minutes":
            round(wasted_s / 60, 1),
            "breaker_open_after_min": opened,
            "closed_again_at_hour": first_back,
            "local_overflow_to_keying": local_over,
            "extract_model_usd": round(usd, 4),
            "people_minutes": round(people_min)}


def main():
    ch = json.loads((CH57 / "change_results.json").read_text())["extraction"]
    doc_cost = {0: ch["grok-4.20 (incumbent)"]["usd"] / 72,
                1: ch["grok-4.3 none"]["usd"] / 72,
                2: ch["grok-4.7 low, US endpoint"]["usd"] / 72}
    ev = day()
    out = {"calls": len(ev), "by_stage_calls": dict(Counter(e[2]
                                                            for e in ev)),
           "normal": run("none", ev, doc_cost)}
    for s in "ABC":
        out[s] = run(s, ev, doc_cost)
    (HERE / "lab59_results.json").write_text(json.dumps(out, indent=1))
    print(out["calls"], out["by_stage_calls"])
    for k in ("normal", "A", "B", "C"):
        print(k, json.dumps(out[k]))


if __name__ == "__main__":
    main()
