"""Hands-on practice before and after agents draft returns (Ch 62).

Every share here is an assumption with a name. 'hands_on' is a return
a junior prepares from the documents, deciding every line; 'review' is
a return a junior checks after an agent drafted it.
"""
from dataclasses import dataclass
from typing import Dict


@dataclass
class Mix:
    returns: int
    tiers: Dict[str, float]          # share of returns by tier
    minutes: Dict[str, float]        # preparer minutes by hand


@dataclass
class Staffing:
    juniors: int
    junior_share: Dict[str, float]   # share of each tier juniors do
    agent_tiers: tuple = ()          # tiers the agent drafts


def per_junior(mix: Mix, st: Staffing) -> Dict:
    hands, review = 0.0, 0.0
    for t, share in mix.tiers.items():
        n = mix.returns * share * st.junior_share.get(t, 0.0)
        if t in st.agent_tiers:
            review += n
        else:
            hands += n
    return {"hands_on": hands / st.juniors,
            "reviewed": review / st.juniors}


def practice_cost(n_returns: int, mix: Mix, tier: str, juniors: int,
                  rate: float, seeds: int = 0,
                  min_per_seed: float = 6.0) -> Dict:
    """Hours and dollars for each junior to prepare n gold returns of a
    tier by hand and review a number of seeded drafts."""
    hours = (n_returns * mix.minutes[tier] + seeds * min_per_seed) / 60
    return {"hours_per_junior": round(hours, 1),
            "hours": round(hours * juniors, 1),
            "usd": round(hours * juniors * rate)}
