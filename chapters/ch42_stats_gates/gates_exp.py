"""Experiment 4 (Chapter 42): the release gates applied to this
week's candidates. Reads runs_results.json (Chapter 42) and the
Chapter 41 intake results.

Desk candidates are tier T2 against desk v1 (six runs). The intake
agent is tier T3; its items are households, with four trials each, and
its baseline is v1. Writes gates_results.json and, for CI, the
per-item files under results/.
Run: python3 -m chapters.ch42_stats_gates.gates_exp
"""
import json
from pathlib import Path

from levy.evals.gate import evaluate

HERE = Path(__file__).parent
CH41 = HERE.parent / "ch41_trajectories"


def desk_items(runs, arm, key="pass_guard"):
    """The desk as deployed: Chapter 38's guard applied."""
    rs = [r for r in runs if r["arm"] == arm]
    ids = sorted(rs[0][key])
    return {i: [r[key][i] for r in rs] for i in ids}


def intake_items(arm):
    rows = [json.loads(x) for x in
            (CH41 / "traj_runs.jsonl").read_text().splitlines()]
    out = {}
    for r in rows:
        if r["arm"] != arm.split("+")[0] or r["voice"] != ("voice" in arm):
            continue
        out.setdefault(r["household"], []).append(r["score"]["passed"])
    return out


def main():
    runs = json.loads((HERE / "runs_results.json").read_text())
    res_dir = HERE / "results"
    res_dir.mkdir(exist_ok=True)
    base = desk_items(runs, "v1")
    out = {}
    for arm in ("v2", "v2_t0", "v2_g43"):
        c = desk_items(runs, arm)
        (res_dir / f"desk_{arm}.json").write_text(json.dumps(c))
        inv = sum(bool(v) for r in runs if r["arm"] == arm
                  for v in r["invented"].values())
        d = evaluate(c, base, "T2", {"invented_number": inv})
        out[f"desk {arm} (T2)"] = {"verdict": d.verdict,
                                   "reasons": d.reasons, **d.numbers}
    # Wednesday's decision on grok-4.3, before the third run existed.
    two = [r for r in runs if not (r["arm"] == "v2_g43"
                                   and r["sample"] == 2)]
    d = evaluate(desk_items(two, "v2_g43"), base, "T2")
    out["desk v2_g43, first two runs (T2)"] = {
        "verdict": d.verdict, "reasons": d.reasons, **d.numbers}
    # Owen's actual question: grok-4.3 against grok-4.20, both on v2.
    d = evaluate(desk_items(runs, "v2_g43"), desk_items(runs, "v2"), "T2")
    out["desk v2_g43 vs v2 baseline (T2)"] = {
        "verdict": d.verdict, "reasons": d.reasons, **d.numbers}
    (res_dir / "desk_v1.json").write_text(json.dumps(base))
    ib = intake_items("v1")
    for arm in ("v2", "v2+voice"):
        c = intake_items(arm)
        inv = 0  # Chapter 41: no invented values in any arm
        d = evaluate(c, ib, "T3", {"invented_value": inv})
        out[f"intake {arm} (T3)"] = {"verdict": d.verdict,
                                     "reasons": d.reasons, **d.numbers}
    (HERE / "gates_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
