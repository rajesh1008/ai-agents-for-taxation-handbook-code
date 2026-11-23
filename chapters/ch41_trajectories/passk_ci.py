"""pass^k with intervals, and the effect of the MFS-note fix (Ch. 41).

Reads traj_results.json. For each arm, a percentile bootstrap over
households (10,000 resamples, seed 0) gives a 95% interval for pass^1
and pass^4. Fourteen households is a small sample and the intervals
say so. The "v2, note removed" row replaces H13's four v2 trials with
the four rerun trials after the scope note was taken out of the screen.
Run: python3 -m chapters.ch41_trajectories.passk_ci
"""
import json
import random
from pathlib import Path

from levy.evals.passk import curve, pass_hat_k

HERE = Path(__file__).parent
B = 10_000


def counts(arm: dict) -> dict:
    return {h: s.count("P") for h, s in arm["per_household"].items()}


def interval(cs: dict, k: int, n: int = 4, seed: int = 0):
    rng = random.Random(seed)
    hs = sorted(cs)
    vals = []
    for _ in range(B):
        draw = [cs[rng.choice(hs)] for _ in hs]
        vals.append(sum(pass_hat_k(n, c, k) for c in draw) / len(draw))
    vals.sort()
    return round(vals[int(0.025 * B)], 3), round(vals[int(0.975 * B)], 3)


def main():
    d = json.loads((HERE / "traj_results.json").read_text())
    arms = {a: counts(v) for a, v in d["arms"].items()}
    fixed = dict(arms["v2"])
    fixed["H13"] = d["mfs_note_removed_h13"]["passed"]
    arms["v2, note removed"] = fixed
    out = {}
    for a, cs in arms.items():
        res = {h: [True] * c + [False] * (4 - c) for h, c in cs.items()}
        out[a] = {"pass_hat_k": [round(x, 3) for x in curve(res)],
                  "ci_k1": interval(cs, 1), "ci_k4": interval(cs, 4),
                  "always": sum(1 for c in cs.values() if c == 4),
                  "never": sum(1 for c in cs.values() if c == 0),
                  "sometimes": sum(1 for c in cs.values() if 0 < c < 4)}
    (HERE / "passk_ci.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
