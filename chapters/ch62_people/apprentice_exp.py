"""Experiment 2: the missing first rung (Chapter 62). ILLUSTRATIVE.

Ashgrove's individual volume and preparer minutes are Chapter 56's
(4,300 returns; 95 minutes by hand on average; $62 an hour). The tier
mix, the minutes per tier, the juniors' shares and the head count are
assumptions, chosen so that the average by hand is about Chapter 56's
95 minutes. The agent drafts simple and moderate returns, as in the
pilot of Chapter 61.
Writes apprentice_results.json.
Run: python3 -m chapters.ch62_people.apprentice_exp
"""
import json
from pathlib import Path

from levy.people.apprentice import Mix, Staffing, per_junior, practice_cost

HERE = Path(__file__).parent
MIX = Mix(returns=4300,
          tiers={"simple": 0.45, "moderate": 0.40, "complex": 0.15},
          minutes={"simple": 60, "moderate": 100, "complex": 180})
SHARE = {"simple": 0.9, "moderate": 0.6, "complex": 0.1}
JUNIORS = 24


def main():
    avg = sum(MIX.tiers[t] * MIX.minutes[t] for t in MIX.tiers)
    before = per_junior(MIX, Staffing(JUNIORS, SHARE))
    after = per_junior(MIX, Staffing(JUNIORS, SHARE,
                                     ("simple", "moderate")))
    simple_only = per_junior(MIX, Staffing(JUNIORS, SHARE, ("simple",)))
    plans = {
        "20 moderate by hand": practice_cost(20, MIX, "moderate",
                                             JUNIORS, 62.0),
        "40 moderate by hand + 40 seeds": practice_cost(
            40, MIX, "moderate", JUNIORS, 62.0, seeds=40),
        "80 moderate by hand + 80 seeds": practice_cost(
            80, MIX, "moderate", JUNIORS, 62.0, seeds=80),
    }
    res = {"avg_minutes": avg, "before": before, "after": after,
           "agent_simple_only": simple_only, "plans": plans,
           "years_to_300_before": round(300 / before["hands_on"], 1),
           "years_to_300_after": round(300 / after["hands_on"], 1)
           if after["hands_on"] else None,
           "years_to_300_simple_only": round(
               300 / simple_only["hands_on"], 1)}
    (HERE / "apprentice_results.json").write_text(json.dumps(res,
                                                             indent=1))
    print(res)


if __name__ == "__main__":
    main()
