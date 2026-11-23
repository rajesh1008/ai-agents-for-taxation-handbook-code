"""Experiment 2: the last twenty per cent, from the book's own data.

Chapter 5 scored eighty units of tax work across six actors and four
layers and decided, by rule, which should be code, an agent within
limits, an agent with a person deciding, or left alone. This
experiment reruns that decision and measures the share of the work
worth doing in which a person must still make the decision, overall
and by layer.
No model calls. Writes work_results.json.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from ..ch05_work_map.score import LAYERS, decide, load

HERE = Path(__file__).parent


def main():
    ops = load()
    d = Counter(decide(o) for o in ops)
    worth = [o for o in ops if decide(o) != "leave"]
    person = [o for o in worth if decide(o) == "agent+human"]
    by_layer = {layer: dict(Counter(decide(o) for o in ops
                                    if o.layer == layer))
                for layer in LAYERS}
    out = {"n": len(ops), "decision": dict(d),
           "worth_doing": len(worth),
           "person_decides": len(person),
           "share_person_of_worth": round(len(person) / len(worth), 3),
           "share_person_of_all": round(len(person) / len(ops), 3),
           "by_layer": by_layer,
           "person_units": [f"{o.id} {o.name}" for o in person]}
    print(json.dumps({k: v for k, v in out.items()
                      if k != "person_units"}, indent=1))
    (HERE / "work_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    main()
