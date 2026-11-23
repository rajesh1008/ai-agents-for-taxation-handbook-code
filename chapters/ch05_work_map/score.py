"""Chapter 5: score tax-AI opportunities and decide augment vs automate.

Scores (1-5) in opportunities.csv are Ashgrove's workshop judgements
for a fictional firm, not measurements. The decision rules are the
chapter's; change them and rerun to see how the portfolio shifts.

  python -m chapters.ch05_work_map.score
"""
import csv
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

CSV = Path(__file__).with_name("opportunities.csv")
LAYERS = ("support", "preparation", "advice", "representation")


@dataclass(frozen=True)
class Opportunity:
    id: str
    actor: str
    layer: str
    name: str
    volume: int
    effort: int
    error_cost: int
    determinism: int
    judgement: int
    data_ready: int
    risk: int

    @property
    def value(self) -> float:
        """What is at stake: how often x (time per unit + cost of an
        error, averaged). Range 1-25."""
        return self.volume * (self.effort + self.error_cost) / 2

    @property
    def feasibility(self) -> float:
        """Can an AI system do it well, safely, with data we have? (1-5)"""
        return round((self.data_ready + (6 - self.judgement)
                      + (6 - self.risk)) / 3, 2)


def load(path=CSV):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        nums = {k: int(r[k]) for k in ("volume", "effort", "error_cost",
                                        "determinism", "judgement",
                                        "data_ready", "risk")}
        o = Opportunity(r["id"], r["actor"], r["layer"], r["name"],
                        **nums)
        for k, v in nums.items():
            if not 1 <= v <= 5:
                raise ValueError(f"{o.id}: {k}={v} outside 1-5")
        if o.layer not in LAYERS:
            raise ValueError(f"{o.id}: unknown layer {o.layer}")
        out.append(o)
    return out


def decide(o: Opportunity) -> str:
    """Return one of: code, agent+human, agent-bounded, leave."""
    if o.value < 6:
        return "leave"                 # not worth building
    if o.layer in ("advice", "representation"):
        return "agent+human"           # a professional decides
    if o.determinism >= 4 and o.judgement <= 2:
        return "code"                  # simpler automation wins
    if o.risk >= 4 or o.judgement >= 4:
        return "agent+human"           # augment: a person decides
    return "agent-bounded"             # automate within limits


def quadrant(o: Opportunity, v_cut=9, f_cut=3.0) -> str:
    hv, hf = o.value >= v_cut, o.feasibility >= f_cut
    return {(True, True): "do first", (True, False): "invest",
            (False, True): "quick win", (False, False): "avoid"}[(hv, hf)]


def main():
    ops = load()
    print(f"{len(ops)} opportunities")
    d = Counter(decide(o) for o in ops)
    print("decision:", dict(sorted(d.items())))
    q = Counter(quadrant(o) for o in ops)
    print("quadrant:", dict(sorted(q.items())))
    print("by layer x decision:")
    for layer in LAYERS:
        c = Counter(decide(o) for o in ops if o.layer == layer)
        print(f"  {layer:15}", dict(sorted(c.items())))
    print("top 10 'do first' by value x feasibility:")
    top = sorted((o for o in ops if quadrant(o) == "do first"),
                 key=lambda o: -o.value * o.feasibility)[:10]
    for o in top:
        print(f"  {o.id} {o.name[:44]:44} v={o.value:4.1f} "
              f"f={o.feasibility:.2f} {decide(o)}")


if __name__ == "__main__":
    main()
