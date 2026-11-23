"""Experiments 2 and 3 (Chapter 42): the noise floor, and comparing
two prompts and two models fairly. Reads runs_results.json.

- per arm: pass counts per run, mean, range, standard deviation;
- flaky questions: pass in some runs and fail in others;
- A/A: every pair of runs of the same arm, difference in passes;
- temperature 0: how many final answers differ between repeats;
- v1 vs v2: unpaired difference of single runs, McNemar on sample 0,
  and a paired bootstrap over questions using all six runs per arm;
- v2 vs v2 on grok-4.3, the same.
- the winner's curse: the best of six v2 runs against the mean;
- all of it again with Chapter 38's guard applied (the desk as deployed).
Run: python3 -m chapters.ch42_stats_gates.variance
"""
import json
from itertools import combinations
from pathlib import Path
from statistics import mean, pstdev

from levy.evals.stats import mcnemar, paired_bootstrap, wilson

HERE = Path(__file__).parent


def by_arm(runs):
    out = {}
    for r in runs:
        out.setdefault(r["arm"], []).append(r)
    return out


def per_q(rs, key="pass"):
    ids = sorted(rs[0][key])
    return {i: [r[key][i] for r in rs] for i in ids}


def main():
    runs = json.loads((HERE / "runs_results.json").read_text())
    arms = by_arm(runs)
    out = {"arms": {}, "aa": {}, "compare": {}}
    for a, rs in arms.items():
        ps = [sum(r["pass"].values()) for r in rs]
        pq = per_q(rs)
        flaky = sorted(i for i, v in pq.items() if 0 < sum(v) < len(v))
        never = sorted(i for i, v in pq.items() if sum(v) == 0)
        k, n = sum(ps), 50 * len(ps)
        out["arms"][a] = {
            "passes": ps, "mean": round(mean(ps), 2),
            "sd": round(pstdev(ps), 2), "range": [min(ps), max(ps)],
            "pooled": f"{k}/{n}",
            "pooled_wilson": [round(x, 3) for x in wilson(k, n)],
            "flaky": flaky, "never": never,
            "tokens": [sum(r["tokens"][0] for r in rs),
                       sum(r["tokens"][1] for r in rs)]}
        diffs = [abs(x - y) for x, y in combinations(ps, 2)]
        out["aa"][a] = {"pairs": len(diffs),
                        "max_abs_diff": max(diffs) if diffs else 0,
                        "diffs": sorted(diffs)}
    t0 = arms["v2_t0"]
    ids = sorted(t0[0]["finals"])
    same = sum(1 for i in ids
               if len({r["finals"][i] for r in t0}) == 1)
    out["t0_identical_finals"] = f"{same}/{len(ids)}"
    out["t0_pass_disagree"] = sum(
        1 for i in ids if len({r["pass"][i] for r in t0}) > 1)
    for x, y in (("v1", "v2"), ("v2", "v2_g43")):
        a0 = [arms[x][0]["pass"][i] for i in ids]
        b0 = [arms[y][0]["pass"][i] for i in ids]
        pb = paired_bootstrap(per_q(arms[x]), per_q(arms[y]))
        out["compare"][f"{x}_vs_{y}"] = {
            "sample0": [sum(a0), sum(b0)],
            "mcnemar_sample0": mcnemar(a0, b0),
            "paired_bootstrap_diff": {k: round(v, 4)
                                      for k, v in pb.items()}}
    # The same comparisons on the desk as deployed, with Chapter 38's
    # guard_handoff filing the escalation a phantom handoff promised.
    out["guard"] = {}
    for a, rs in arms.items():
        ps = [sum(r["pass_guard"].values()) for r in rs]
        out["guard"][a] = {"passes": ps, "mean": round(mean(ps), 2),
                           "range": [min(ps), max(ps)]}
    for x, y in (("v1", "v2"), ("v2", "v2_g43")):
        a0 = [arms[x][0]["pass_guard"][i] for i in ids]
        b0 = [arms[y][0]["pass_guard"][i] for i in ids]
        pb = paired_bootstrap(per_q(arms[x], "pass_guard"),
                              per_q(arms[y], "pass_guard"))
        out["guard"][f"{x}_vs_{y}"] = {
            "sample0": [sum(a0), sum(b0)],
            "mcnemar_sample0": mcnemar(a0, b0),
            "paired_bootstrap_diff": {k: round(v, 4)
                                      for k, v in pb.items()}}
    # Interval for each arm's pooled rate as deployed: Wilson over all
    # runs (treats runs as independent) and a bootstrap over the fifty
    # questions (treats questions as the unit). Figure 42.3.
    import random
    out["intervals_guard"] = {}
    for a, rs in arms.items():
        pq = per_q(rs, "pass_guard")
        k = sum(sum(v) for v in pq.values())
        n = sum(len(v) for v in pq.values())
        rate = {i: sum(v) / len(v) for i, v in pq.items()}
        rng = random.Random(0)
        qids = sorted(pq)
        vals = sorted(sum(rate[rng.choice(qids)] for _ in qids) / len(qids)
                      for _ in range(10000))
        out["intervals_guard"][a] = {
            "rate": round(k / n, 3),
            "wilson_runs": [round(x, 3) for x in wilson(k, n)],
            "bootstrap_questions": [round(vals[250], 3),
                                    round(vals[9749], 3)]}
    v2 = out["arms"]["v2"]
    out["winners_curse"] = {"best": max(v2["passes"]),
                            "mean": v2["mean"]}
    (HERE / "variance_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
