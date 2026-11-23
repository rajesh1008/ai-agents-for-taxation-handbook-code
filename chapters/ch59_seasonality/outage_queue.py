"""Experiment 4: an outage on 14 April meets the review queue
(Chapter 59).

Chapter 58's queue on the 2026 curve (season_curve.py), highest tier
first. On 14 April (the working day before the deadline) the whole
provider fails from 10:00, as in Lab 59's Scenario C, and the Pune
team must confirm the local model's extractions: 1,896 people-minutes
(Lab 59; ILLUSTRATIVE planning minutes). Those minutes are taken from
the same first reviewers, as blocks of work that arrive at 10:00 on
14 April and go ahead of every return (they're what lets returns move
at all). Compared with the same day without an outage (which is also the case
where a separate team does the confirming), for 5, 6 and 7 reviewers.
The p95 wait includes the eight blocks, whose waits are zero.
Writes outage_queue.json.
Run: python3 -m chapters.ch59_seasonality.outage_queue
"""
import json
from pathlib import Path

from chapters.ch58_human_review import queue_exp as Q

HERE = Path(__file__).parent
CONFIRM_MIN = json.loads((HERE / "lab59_results.json").read_text())[
    "C"]["people_minutes"]


def run(share, reviewers, outage):
    saved = list(Q.PLAN["week_share"])
    Q.PLAN["week_share"] = share
    items, _ = Q.arrivals()
    Q.PLAN["week_share"] = saved
    if outage:
        day = Q.DEADLINE_DAY - 1
        at = day * Q.MIN_PER_DAY + 2 * 60        # 10:00, day from 08:00
        blocks = 8
        for _ in range(blocks):
            items.append({"t": at, "tier": "high", "due": 10 ** 9,
                          "need": CONFIRM_MIN / blocks, "block": True})
        items.sort(key=lambda x: x["t"])
    r = Q.simulate(items, reviewers, "risk")
    if outage:
        r["items"] -= 8
    return r


def main():
    share = json.loads((HERE / "season_results.json").read_text())[
        "ashgrove_profile_2026"]
    out = {"confirm_minutes": CONFIRM_MIN}
    for c in (5, 6, 7):
        out[c] = {"no_outage": run(share, c, False),
                  "outage": run(share, c, True)}
    (HERE / "outage_queue.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
