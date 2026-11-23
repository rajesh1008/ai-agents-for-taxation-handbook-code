"""Experiment 3 (Chapter 51): pattern, rubber stamps and shadow AI.

A synthetic season's review log: 18 preparers, 6 reviewers, 2,400
returns, each with the agent's drafted items and how many the preparer
verified against a source. Two faults are seeded: preparer P07 skips
verification far more often than the others, and reviewer R4 signs
without opening the evidence on a third of returns. The detector is
swept over thresholds to show the trade between catching the seeded
faults and flagging ordinary noise.
Then 30 days of web-proxy logs for 60 staff with three seeded users
pasting client material into public AI services, one of them using
the consumer site of the firm's own model vendor.
Run: python3 -m chapters.ch51_circular230.supervision_exp
"""
import json
import random
from pathlib import Path

from levy.practice.supervision import (Egress, Review, pattern,
                                       rubber_stamps, shadow_ai)

HERE = Path(__file__).parent


def reviews(seed=51):
    rng = random.Random(seed)
    preps = [f"P{i:02d}" for i in range(1, 19)]
    revs = [f"R{i}" for i in range(1, 7)]
    out = []
    for n in range(2400):
        p, r = rng.choice(preps), rng.choice(revs)
        items = rng.randint(4, 30)
        miss = 0.12 if p == "P07" else rng.choice((0.01, 0.02, 0.03))
        unv = sum(rng.random() < miss for _ in range(items))
        skip = 0.33 if r == "R4" else 0.05
        out.append(Review(p, r, f"T{n:04d}", items, items - unv,
                          rng.random() >= skip))
    return out


def proxy(seed=51):
    rng = random.Random(seed + 1)
    users = [f"u{i:02d}" for i in range(60)]
    hosts = ["portal.ashgrove.example", "irs.gov", "outlook.office.com",
             "gateway.ashgrove.example", "chatgpt.com", "grok.com",
             "claude.ai", "gemini.google.com"]
    log = []
    for _ in range(30):
        for u in users:
            for _ in range(rng.randint(20, 60)):
                h = rng.choice(hosts[:4])
                log.append(Egress(u, h, rng.randint(200, 60_000)))
            if rng.random() < 0.15:   # reading an AI site, no upload
                log.append(Egress(u, rng.choice(hosts[4:]),
                                  rng.randint(300, 1_500)))
    for u, h, n in (("u13", "chatgpt.com", 9), ("u41", "grok.com", 4),
                    ("u52", "gemini.google.com", 1)):
        for _ in range(n):
            log.append(Egress(u, h, rng.randint(6_000, 90_000)))
    return log


def main():
    rv = reviews()
    sweep = []
    for th in (0.02, 0.03, 0.04, 0.05, 0.08):
        found = pattern(rv, 10, th)
        sweep.append({"threshold": th, "flagged": sorted(found),
                      "P07": "P07" in found})
        print("pattern", th, sorted(found))
    p07 = pattern(rv, 10, 0.05).get("P07")
    rs = [{"max_share": s, "flagged": rubber_stamps(rv, 10, s)}
          for s in (0.1, 0.2)]
    print("stamps", rs)
    log = proxy()
    sh = shadow_ai(log, approved={"gateway.ashgrove.example"})
    sh = {u: {**v, "hosts": sorted(v["hosts"])} for u, v in sh.items()}
    small = sum(1 for e in log if e.host in
                ("chatgpt.com", "grok.com", "claude.ai",
                 "gemini.google.com") and e.bytes_out < 2000)
    print("shadow", sh, "small visits ignored", small)
    out = {"sweep": sweep, "P07": p07, "rubber": rs, "shadow": sh,
           "proxy_rows": len(log), "small_ai_visits": small,
           "returns": len(rv)}
    (HERE / "supervision_results.json").write_text(
        json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
