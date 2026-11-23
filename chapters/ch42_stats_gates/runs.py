"""Repeated runs of the answer desk (Chapter 42).

Chapter 38's desk, scored by Chapter 38's code checks (with the
"stay" repair from checks42), run again and
again to see how much a pass rate moves when nothing has changed.

Arms (fifty questions each run):
- v1, samples 0-5, temperature 0.7 (samples 0 and 1 are Chapter 38's);
- v2, samples 0-5, temperature 0.7 (sample 0 is Chapter 38's);
- v2 at temperature 0, three repeats (distinct cache keys);
- v2 on grok-4.3, samples 0-2, temperature 0.7 (sample 2 added when
  the T2 gate asked for a third run).
Every request is cached; LEVY_BACKEND=replay forbids network calls.
Writes runs_results.json (per run, per question: all_pass with and
without Chapter 38's guard_handoff, failed checks, finals, tokens).
Run: python3 -m chapters.ch42_stats_gates.runs
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from levy.llm import xai_tools
from chapters.ch38_eval_foundations import checks, desk
from chapters.ch42_stats_gates.checks42 import checks42, invented

HERE = Path(__file__).parent
G43 = "grok-4.3"
RUNS = ([("v1", s, 0.7, xai_tools.MODEL) for s in range(6)]
        + [("v2", s, 0.7, xai_tools.MODEL) for s in range(6)]
        + [("v2_t0", 100 + r, 0.0, xai_tools.MODEL) for r in range(3)]
        + [("v2_g43", s, 0.7, G43) for s in range(3)])
SYSTEMS = {"v1": desk.SYSTEM, "v2": desk.SYSTEM_V2,
           "v2_t0": desk.SYSTEM_V2, "v2_g43": desk.SYSTEM_V2}


def run_one(arm, sample, temp, model):
    qs = desk.questions()
    system = SYSTEMS[arm]

    def one(q):
        user = f"Client file {q['case']}.\n\n{q['q']}"
        return xai_tools.run(system, user, desk.TOOLS, desk.FNS,
                             task_id=q["id"], temperature=temp,
                             sample=sample, model=model)
    with ThreadPoolExecutor(6) as ex:
        traces = list(ex.map(one, qs))
    cs = checks42()   # Chapter 38's checks, "stay" repaired
    res = checks.run_all(qs, traces, cs)
    for q, t in zip(qs, traces):   # Chapter 38's guard, as deployed
        desk.guard_handoff(t, q["case"])
    guarded = checks.run_all(qs, traces, cs)
    return {"arm": arm, "sample": sample, "temperature": temp,
            "model": model,
            "pass": {r["id"]: bool(r["all_pass"]) for r in res["rows"]},
            "failed_checks": {r["id"]: [c.__name__ for c in cs
                                        if r[c.__name__] is False]
                              for r in res["rows"]},
            "pass_guard": {r["id"]: bool(r["all_pass"])
                           for r in guarded["rows"]},
            "failed_guard": {r["id"]: [c.__name__ for c in cs
                                       if r[c.__name__] is False]
                             for r in guarded["rows"]},
            "invented": {q["id"]: invented(q, t)
                         for q, t in zip(qs, traces)},
            "finals": {q["id"]: t.final for q, t in zip(qs, traces)},
            "tokens": [res["summary"]["input_tokens"],
                       res["summary"]["output_tokens"]]}


def main():
    out = []
    for arm, s, temp, model in RUNS:
        r = run_one(arm, s, temp, model)
        out.append(r)
        print(arm, s, sum(r["pass"].values()), r["tokens"], flush=True)
    (HERE / "runs_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
