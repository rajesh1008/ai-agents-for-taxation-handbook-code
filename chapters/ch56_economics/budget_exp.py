"""Experiment 4: a runaway retry loop on 14 April, with and without
the meter (Chapter 56).

A simulated peak day: 330 individual returns between 08:00 and 18:00,
each making the measured calls of Experiment 2 (cascade extraction of
11 documents, a note, a review, a letter) at their measured token
sizes. At 14:00 a faulty release makes the review stage retry on every
reply and append the previous reply to the prompt, 1,500 tokens a turn,
one call every 4 seconds per stuck return, until the day ends or
something stops it. Prices from levy/economics/prices.py, including
the long-context rate once a prompt reaches 200,000 tokens.
Three policies: no meter; a per-return cap only; the full meter
(per-return cap, token rate limit and a stage kill switch at five times
the stage's expected hourly spend).
The provider's own limits are simulated too, as published for this
model on the us-east-1 cluster when read (docs.x.ai, 22 Nov 2026):
1,800 requests and 10,000,000 tokens a minute, prompts up to 1,000,000
tokens. A request over a limit is refused (429 or 400) and not billed.
Pure simulation. Writes budget_results.json.
Run: python3 -m chapters.ch56_economics.budget_exp
"""
import json
import random
from pathlib import Path

from levy.economics.budget import ALLOW, TRIPPED, Meter
from levy.economics.prices import cost, LONG_CONTEXT

HERE = Path(__file__).parent
G420 = "grok-4.20-0309-non-reasoning"
DAY0, DAY1, BUG = 8 * 3600, 18 * 3600, 14 * 3600
N, GROW, EVERY = 330, 1500, 4
RPM, TPM, MAX_PROMPT = 1800, 10_000_000, 1_000_000


def sizes():
    s = json.loads((HERE / "stage_results.json").read_text())
    out = {}
    for k in ("note", "review", "letter"):
        t = s["stages"][k]
        out[k] = (t["prompt"] // t["calls"], t["completion"] // t["calls"])
    c = s["cascade"]
    t = s[G420]
    per_doc = (t["prompt"] // t["calls"], t["completion"] // t["calls"])
    model_docs = c["model"] + c["person"]
    out["extract_share"] = model_docs / s["docs"]
    out["extract"] = per_doc
    return out


def events(seed=56):
    rng = random.Random(seed)
    sz = sizes()
    ev = []
    for i in range(N):
        t = rng.uniform(DAY0, DAY1 - 1800)
        u = f"R{i:03d}"
        for _ in range(11):
            if rng.random() < sz["extract_share"]:
                ev.append((t, u, "extract", *sz["extract"]))
                t += 3
        for st in ("note", "review", "letter"):
            if st == "review" and t >= BUG:
                p, o = sz["review"]
                k = 0
                while t < DAY1:
                    ev.append((t, u, "review", p + k * GROW, o))
                    k += 1
                    t += EVERY
                break
            ev.append((t, u, st, *sz[st]))
            t += 5
    return sorted(ev), sz


def run(ev, meter=None):
    from collections import deque
    spent, calls, denied, stuck_spend = 0.0, 0, 0, 0.0
    long_calls, refused = 0, 0
    tripped_at = None
    win = deque()
    for t, u, st, p, o in ev:
        usd = cost(G420, p, o)
        if meter is not None:
            d = meter.request(t, u, st, p + o, usd)
            if d != ALLOW:
                denied += 1
                if d == TRIPPED and tripped_at is None:
                    tripped_at = t
                continue
        if p > MAX_PROMPT:
            refused += 1
            continue
        while win and win[0][0] <= t - 60:
            win.popleft()
        if (len(win) + 1 > RPM
                or sum(k for _, k in win) + p + o > TPM):
            refused += 1
            continue
        win.append((t, p + o))
        spent += usd
        calls += 1
        long_calls += p >= LONG_CONTEXT
        if st == "review" and t >= BUG:
            stuck_spend += usd
    return {"usd": round(spent, 2), "calls": calls, "denied": denied, "refused_by_provider": refused,
            "long_context_calls": long_calls,
            "review_after_bug_usd": round(stuck_spend, 2),
            "tripped_at": None if tripped_at is None else
            "%02d:%02d" % (tripped_at // 3600, tripped_at % 3600 // 60)}


def main():
    ev, sz = events()
    normal = [e for e in ev if not (e[2] == "review" and e[0] >= BUG
                                    and e[3] > sz["review"][0])]
    per_hr = {}
    base = run(normal)
    for st in ("extract", "note", "review", "letter"):
        usd = sum(cost(G420, p, o) for _, _, s, p, o in normal if s == st)
        per_hr[st] = usd / 10
    res = {"normal_day": base, "expected_per_hour": per_hr,
           "stuck_returns": len({e[1] for e in ev if e[2] == "review"
                                 and e[0] >= BUG})}
    res["no_meter"] = run(ev)
    res["unit_cap_only"] = run(ev, Meter(unit_cap=0.05, month_cap=1e9,
                                         tokens_per_min=10**12,
                                         expected_per_hour={}))
    res["full_meter"] = run(ev, Meter(unit_cap=0.05, month_cap=1e9,
                                      tokens_per_min=2_000_000,
                                      expected_per_hour=per_hr))
    (HERE / "budget_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
