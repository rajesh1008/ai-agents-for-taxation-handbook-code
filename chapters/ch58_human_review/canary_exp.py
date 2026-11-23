"""Experiment 3: how many seeded errors does it take to measure a
reviewer? (Chapter 58)

Pure statistics, no people and no model calls.
  1 Seeds needed for a 95% Wilson interval of a given half-width at
    true catch rates of 0.5, 0.7, 0.9 and 0.97.
  2 What one week of seeds says: for the team's busiest week in
    Experiment 2 (204 review hours, about 510 reviews at 24 minutes)
    and for one reviewer's week (45 hours, about 112 reviews), seeding
    shares of 1%, 2% and 5%.
  3 Power: the share of simulated periods in which a fall in catch
    rate from 0.9 to 0.7 is detected (the interval's upper bound drops
    below 0.9), against the false-alarm share when nothing changed,
    for one, two and four weeks of seeds.
  4 Chapter 56's open question: its silent-error analysis compared
    reviewer catch rates of 0.5 and 0.9. How many seeds separate them?
Writes canary_results.json.
Run: python3 -m chapters.ch58_human_review.canary_exp
"""
import json
from pathlib import Path

from levy.review.canary import detect_drop, estimate, plan, seeds_for_width

HERE = Path(__file__).parent
WEEK = {"team": 510, "reviewer": 112}


def main():
    out = {"width": {}, "week": {}, "power": {}}
    for p in (0.5, 0.7, 0.9, 0.97):
        out["width"][p] = {hw: seeds_for_width(p, hw)
                           for hw in (0.10, 0.05)}
    for who, size in WEEK.items():
        out["week"][who], out["power"][who] = {}, {}
        for share in (0.01, 0.02, 0.05):
            n = plan(size, share)
            k = round(0.9 * n)
            out["week"][who][share] = {"seeds": n,
                                       "if_90pct": estimate(k, n)}
            out["power"][who][share] = {
                w: detect_drop(0.9, 0.7, n, weeks=w) for w in (1, 2, 4)}
    # separating 0.5 from 0.9: smallest n where the intervals at those
    # rates don't overlap
    n = 2
    while True:
        a = estimate(round(0.5 * n), n)
        b = estimate(round(0.9 * n), n)
        if a["hi"] < b["lo"]:
            break
        n += 1
    out["separate_50_90"] = {"n": n, "at_50": a, "at_90": b}
    (HERE / "canary_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
