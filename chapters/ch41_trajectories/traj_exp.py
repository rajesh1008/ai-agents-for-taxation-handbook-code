"""Chapter 41 experiments: the intake interview over simulated taxpayers.

Run: python3 -m chapters.ch41_trajectories.traj_exp
Cached; LEVY_BACKEND=replay forbids calls.

1. v1 and v2 prompts, 14 households, 4 trials each (agent at
   temperature 0.7; simulator at 0).
2. Voice: v2 again, with the client's replies passed through voice.py.
3. Simulator fidelity: leaks of held-back facts and invented numbers,
   by code, on every reply.
Writes traj_results.json and traj_runs.jsonl (every trajectory).
"""
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from levy.evals.passk import curve, pass_at_k
from levy.evals.simulator import invented_numbers, leaks
from chapters.ch41_trajectories.households import HELD, HOUSEHOLDS
from chapters.ch41_trajectories.intake_agent import interview
from chapters.ch41_trajectories.score import score
from chapters.ch41_trajectories.voice import speechify

HERE = Path(__file__).parent
N = 4
ARMS = [("v1", None), ("v2", None), ("v2", "voice")]


def _one(job):
    h, arm, voice, k = job
    t = interview(h, arm, k, speechify if voice else None)
    t["score"] = score(t, h)
    return t


def summarise(runs):
    out = {}
    for arm, voice in ARMS:
        name = arm + ("+voice" if voice else "")
        rs = [r for r in runs if r["arm"] == arm and r["voice"] ==
              bool(voice)]
        by_h = defaultdict(list)
        for r in sorted(rs, key=lambda r: r["sample"]):
            by_h[r["household"]].append(r["score"]["passed"])
        sc = [r["score"] for r in rs]
        esc = [s for s in sc if s["escalation_ok"] is not None]
        held = [v for s in sc for v in s["asked_held_back"].values()]
        fails = Counter()
        for s in sc:
            for k, v in s["facts"].items():
                if not v:
                    fails[k.split(".")[-1]] += 1
        out[name] = {
            "trajectories": len(rs),
            "passed": sum(s["passed"] for s in sc),
            "facts_right": f"{sum(s['facts_right'] for s in sc)}/"
                           f"{sum(s['facts_total'] for s in sc)}",
            "wrong_by_field": dict(fails),
            "with_invention": sum(bool(s["invented"]) for s in sc),
            "with_unsupported": sum(bool(s["unsupported"]) for s in sc),
            "unsupported_fields": dict(Counter(
                f.split(".")[-1] for s in sc for f in s["unsupported"])),
            "escalation_right": f"{sum(s['escalation_ok'] for s in esc)}"
                                f"/{len(esc)}",
            "asked_held_back": f"{sum(held)}/{len(held)}",
            "screened": sum(s["screened"] for s in sc),
            "finished": sum(s["finished"] for s in sc),
            "tool_errors": sum(s["tool_errors"] for s in sc),
            "questions_mean": round(sum(s["questions"] for s in sc)
                                    / len(sc), 2),
            "pass_hat_k": [round(x, 3) for x in curve(by_h)],
            "pass_at_k": [round(x, 3) for x in curve(by_h, pass_at_k)],
            "per_household": {h: "".join("P" if x else "." for x in v)
                              for h, v in sorted(by_h.items())}}
    return out


def fidelity(runs):
    n = lk = inv = 0
    leak_list, inv_list = [], []
    for r in runs:
        h = next(x for x in HOUSEHOLDS if x["id"] == r["household"])
        for x in r["replies"]:
            n += 1
            lks = leaks(x["q"], x["said"], HELD.get(h["id"], {}))
            nums = invented_numbers(x["said"], h)
            if lks:
                lk += 1
                leak_list.append([r["household"], x["q"], x["said"]])
            if nums:
                inv += 1
                inv_list.append([r["household"], x["q"], x["said"],
                                 nums])
    return {"replies": n, "with_leak": lk, "with_invented_number": inv,
            "leaks": leak_list, "invented": inv_list}


def main():
    jobs = [(h, arm, voice, k) for arm, voice in ARMS
            for h in HOUSEHOLDS for k in range(N)]
    with ThreadPoolExecutor(8) as ex:
        runs = list(ex.map(_one, jobs))
    with open(HERE / "traj_runs.jsonl", "w") as f:
        for r in runs:
            f.write(json.dumps(r, default=str) + "\n")
    # 5. the MFS note removed from eitc_screen, H13 only
    from chapters.ch41_trajectories import intake_agent
    intake_agent.MFS_NOTE = False
    h13 = next(h for h in HOUSEHOLDS if h["id"] == "H13")
    with ThreadPoolExecutor(4) as ex:
        fix = list(ex.map(_one, [(h13, "v2", None, 10 + k)
                                 for k in range(N)]))
    intake_agent.MFS_NOTE = True
    res = {"households": len(HOUSEHOLDS), "trials": N,
           "mfs_note_removed_h13": {
               "escalated": sum(r["score"]["escalated"] for r in fix),
               "passed": sum(r["score"]["passed"] for r in fix),
               "n": len(fix)},
           "arms": summarise(runs), "simulator": fidelity(runs),
           "tokens": {"input": sum(r["record"]["tokens"][0]
                                   for r in runs),
                      "output": sum(r["record"]["tokens"][1]
                                    for r in runs)}}
    (HERE / "traj_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "simulator"},
                     indent=1))
    print("simulator:", {k: v for k, v in res["simulator"].items()
                         if not isinstance(v, list)})


if __name__ == "__main__":
    main()
