"""Experiment 2: the review queue in season (Chapter 58).

A simulation of Pune's first-review queue for the 2028 season, 12
weeks from Monday 24 January, six working days a week, 08:00 to 17:30
with 7.5 productive hours per reviewer. Returns arrive by a weekly
profile and an hourly Poisson process. Each needs one first review.
All volumes, profiles and minutes are Ashgrove's planning figures
(ILLUSTRATIVE): 4,300 individual returns (Chapter 56), 24 reviewer
minutes per return on average with agents (Chapter 56's ASSUMPTIONS),
lognormal spread. Each return has a tier: 70% low, 25% medium, 5% high,
and a due time: 5, 3 and 2 working days after arrival, and never later
than 15 April 12:00. Returns arriving after that are extensions and
are counted, not queued.
Three questions:
  1 staffing: how many reviewers keep every return within its due time
    when each review takes the minutes it needs?
  2 policy: first in, first out; earliest due first; highest risk
    tier first, then earliest due.
  3 pressure (also for 18, 30 and 36 minutes a review, the cost of
    different review designs): if staffing is short and the deadline
    is fixed, how many review minutes must be skipped or rushed to
    finish on time?
No model calls. Writes queue_results.json.
Run: python3 -m chapters.ch58_human_review.queue_exp
"""
import heapq
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).parent
PLAN = {
    "returns": 4300, "weeks": 12, "days_per_week": 6,
    "hours_per_day": 7.5,
    "week_share": [0.02, 0.04, 0.07, 0.10, 0.12, 0.12, 0.11, 0.10, 0.10,
                   0.09, 0.08, 0.05],
    "mean_min": 24.0, "sd_min": 10.0,
    "tiers": {"low": (0.70, 5), "medium": (0.25, 3), "high": (0.05, 2)},
}
MIN_PER_DAY = PLAN["hours_per_day"] * 60
RANK = {"high": 0, "medium": 1, "low": 2}
DEADLINE_DAY = 11 * 6 + 3        # 15 April is day 3 of week 12 (0-based)


def lognormal(rng, mean, sd):
    s2 = math.log(1 + (sd / mean) ** 2)
    return rng.lognormvariate(math.log(mean) - s2 / 2, math.sqrt(s2))


def arrivals(seed=58, mean_min=None):
    rng = random.Random(seed)
    items = []
    days = PLAN["weeks"] * PLAN["days_per_week"]
    for day in range(days):
        w = day // PLAN["days_per_week"]
        lam = PLAN["returns"] * PLAN["week_share"][w] / PLAN["days_per_week"]
        n = 0
        # Poisson by inversion of exponential gaps across the day
        t = rng.expovariate(lam)
        while t < 1.0:
            n += 1
            t += rng.expovariate(lam)
        for _ in range(n):
            at = day * MIN_PER_DAY + rng.random() * MIN_PER_DAY
            r = rng.random()
            acc = 0
            for tier, (share, due) in PLAN["tiers"].items():
                acc += share
                if r < acc:
                    break
            due_t = min(at + due * MIN_PER_DAY,
                        (DEADLINE_DAY + 0.5) * MIN_PER_DAY)
            items.append({"t": at, "tier": tier, "due": due_t,
                          "need": lognormal(rng, mean_min or
                                            PLAN["mean_min"],
                                            PLAN["sd_min"])})
    items.sort(key=lambda x: x["t"])
    cut = (DEADLINE_DAY + 0.5) * MIN_PER_DAY
    late_arrivals = [x for x in items if x["t"] >= cut]
    return [x for x in items if x["t"] < cut], len(late_arrivals)


def simulate(items, reviewers, policy="fifo"):
    """Working-minute clock; each reviewer takes the next item by
    policy when free. Returns lateness and waits."""
    free = [0.0] * reviewers
    heapq.heapify(free)
    queue, i, done = [], 0, []
    n = len(items)
    while i < n or queue:
        now = heapq.heappop(free)
        while i < n and items[i]["t"] <= now:
            it = items[i]
            key = (it["t"] if policy == "fifo" else it["due"]
                   if policy == "due" else
                   (RANK[it["tier"]], it["due"]))
            heapq.heappush(queue, (key, i))
            i += 1
        if not queue:
            nxt = items[i]["t"]
            heapq.heappush(free, nxt)
            continue
        _, j = heapq.heappop(queue)
        it = items[j]
        end = now + it["need"]
        done.append({"tier": it["tier"], "wait": now - it["t"],
                     "late": end > it["due"], "end": end,
                     "after_deadline": end > (DEADLINE_DAY + 0.5)
                     * MIN_PER_DAY})
        heapq.heappush(free, end)
    out = {"items": len(done)}
    waits = sorted(d["wait"] / MIN_PER_DAY for d in done)
    out["p95_wait_days"] = round(waits[int(0.95 * len(waits))], 2)
    out["late"] = sum(d["late"] for d in done)
    out["late_high"] = sum(d["late"] for d in done if d["tier"] == "high")
    out["after_15_april"] = sum(d["after_deadline"] for d in done)
    return out


def pressure(items, reviewers):
    """Minutes of review that can't be given by each item's due time
    if every item must be finished by then: a fluid bound by day."""
    days = PLAN["weeks"] * PLAN["days_per_week"]
    need_by = [0.0] * (days + 1)
    for it in items:
        d = min(int(it["due"] // MIN_PER_DAY), days)
        need_by[d] += it["need"]
    cum_need = cum_cap = short = 0.0
    worst = 0.0
    for d in range(days + 1):
        cum_need += need_by[d]
        cum_cap += reviewers * MIN_PER_DAY
        gap = max(0.0, cum_need - cum_cap)
        worst = max(worst, gap)
    total = sum(it["need"] for it in items)
    return {"worst_gap_min": round(worst), "share_of_need":
            round(worst / total, 4)}


def peak_week(items):
    w = [0.0] * PLAN["weeks"]
    for it in items:
        w[int(it["t"] // MIN_PER_DAY) // PLAN["days_per_week"]] += it["need"]
    return [round(x / 60, 1) for x in w]


def main():
    items, ext = arrivals()
    out = {"returns": len(items), "arrive_after_deadline": ext,
           "plan": PLAN,
           "review_hours_by_week": peak_week(items),
           "reviewer_hours_per_week": PLAN["hours_per_day"]
           * PLAN["days_per_week"]}
    out["staffing"] = {}
    for c in (3, 4, 5, 6, 8):
        out["staffing"][c] = {
            "fifo": simulate(items, c, "fifo"),
            "due_first": simulate(items, c, "due"),
            "risk_first": simulate(items, c, "risk"),
            "pressure": pressure(items, c)}
    out["minutes_sensitivity"] = {}
    for m in (18, 24, 30, 36):
        its, _ = arrivals(mean_min=m)
        out["minutes_sensitivity"][m] = {
            c: {"pressure": pressure(its, c),
                "late": simulate(its, c, "risk")["late"],
                "p95_wait_days": simulate(its, c, "risk")["p95_wait_days"]}
            for c in (4, 5)}
    (HERE / "queue_results.json").write_text(json.dumps(out, indent=1))
    print(out["returns"], out["review_hours_by_week"])
    for c, v in out["staffing"].items():
        print(c, v)
    for m, v in out["minutes_sensitivity"].items():
        print("minutes", m, v)


if __name__ == "__main__":
    main()
