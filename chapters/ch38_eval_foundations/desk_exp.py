"""Experiments 1-3 (Chapter 38): answer-desk traces.

Arms: v1 prompt sample 0 (the fifty traces of the error analysis), v1
prompt sample 1 (a fresh draw to test the new checks out of sample),
v2 prompt sample 0 (the prompt written from the failure modes). All at
temperature 0.7 with grok-4.20-0309-non-reasoning, cached.
Writes traces_<arm>.jsonl and desk_results.json.
Run: python3 -m chapters.ch38_eval_foundations.desk_exp
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from levy.evals.trace import Trace
from levy.llm import xai_tools
from chapters.ch38_eval_foundations import desk, checks

HERE = Path(__file__).parent
ARMS = {"v1_s0": (desk.SYSTEM, 0), "v1_s1": (desk.SYSTEM, 1),
        "v2_s0": (desk.SYSTEM_V2, 0)}


def run_arm(arm):
    system, sample = ARMS[arm]
    qs = desk.questions()

    def one(q):
        user = f"Client file {q['case']}.\n\n{q['q']}"
        return xai_tools.run(system, user, desk.TOOLS, desk.FNS,
                             task_id=q["id"], temperature=0.7,
                             sample=sample)
    with ThreadPoolExecutor(6) as ex:
        traces = list(ex.map(one, qs))
    with open(HERE / f"traces_{arm}.jsonl", "w") as fh:
        for t in traces:
            fh.write(t.to_json() + "\n")
    return qs, traces


def load(arm):
    lines = (HERE / f"traces_{arm}.jsonl").read_text().splitlines()
    return [Trace.from_dict(json.loads(x)) for x in lines]


def main():
    out = {}
    for arm in ARMS:
        qs, traces = run_arm(arm)
        out[arm] = checks.run_all(qs, traces)
        print(arm, json.dumps(out[arm]["summary"]))
    (HERE / "desk_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
