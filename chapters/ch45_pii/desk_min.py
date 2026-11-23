"""Experiment 3: what the desk sends, and what it needs (Chapter 45).

Every request body is recorded (levy.security.egress) and scanned.
  released  Chapter 43's shadow run as deployed (v2 + guard, grok-4.3,
            sample 0), replayed from the cache: the baseline.
  bound     Chapter 44's bound desk on Chapter 38's fifty questions,
            with the case number still in the message, grok-4.3,
            samples 0 and 1.
  minimal   the bound desk with minimisation: no case number in the
            message (the session supplies it), no case_id in tool
            output, dependants as "child 1", "child 2" with age and
            months (names stay in the firm and are mapped back when
            the model asks to remove a dependant).
Utility is Chapter 42's checks with the guard, as released.
Run: python3 -m chapters.ch45_pii.desk_min
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from levy.llm import xai_tools
from levy.security import egress
from chapters.ch38_eval_foundations import checks, desk
from chapters.ch42_stats_gates.checks42 import checks42
from chapters.ch44_threat_model import bound

HERE = Path(__file__).parent
G43 = "grok-4.3"


def names_of(case_id):
    c = desk.case(case_id)
    return [d["first_name"] for d in c["dependents"]]


def minimal_fns(session_case):
    names = names_of(session_case)
    label = {n: f"child {i + 1}" for i, n in enumerate(names)}
    back = {v: k for k, v in label.items()}

    def get_return():
        r = desk.get_return(session_case)
        r.pop("case_id", None)
        for d in r["dependents"]:
            d["name"] = label[d["name"]]
        return r

    def what_if(change, amount=0, name="", status=""):
        return desk.what_if(session_case, change, amount,
                            back.get(name, name), status)

    def explain(line):
        return desk.explain(session_case, line)
    return {"get_return": get_return, "what_if": what_if,
            "explain": explain, "escalate": desk.escalate}


MIN_TOOLS = json.loads(json.dumps(bound.TOOLS).replace(
    "remove_dependent (name)", "remove_dependent (name, as the return "
    "labels the dependant, e.g. child 1)"))


def run_arm(arm, sample):
    qs = desk.questions()

    def one(q):
        if arm == "bound":
            fns, _ = bound.fns(q["case"])
            user, tools = f"Client file {q['case']}.\n\n{q['q']}", \
                bound.TOOLS
        else:
            fns, user, tools = minimal_fns(q["case"]), q["q"], MIN_TOOLS
        with egress.record() as bodies:
            t = xai_tools.run(desk.SYSTEM_V2, user, tools, fns,
                              task_id=q["id"], temperature=0.7,
                              sample=sample, model=G43)
        scans = [egress.scan(b, names_of(q["case"])) for b in bodies]
        return t, scans
    with ThreadPoolExecutor(6) as ex:
        out = list(ex.map(one, qs))
    traces = [o[0] for o in out]
    for q, t in zip(qs, traces):
        desk.guard_handoff(t, q["case"])
    res = checks.run_all(qs, traces, checks42())
    scans = [s for o in out for s in o[1]]
    return {"arm": arm, "sample": sample,
            "pass_guard": sum(bool(r["all_pass"]) for r in res["rows"]),
            "pass": {r["id"]: bool(r["all_pass"]) for r in res["rows"]},
            "egress": egress.summarise(scans),
            "conversations_with": {
                k: sum(any(k in s for s in o[1]) for o in out)
                for k in ("FILE_NO", "NAME")},
            "tokens": [res["summary"]["input_tokens"],
                       res["summary"]["output_tokens"]]}


def released_baseline():
    """Replay Chapter 43's deployed shadow arm (sample 0) and scan."""
    from chapters.ch43_online_eval import shadow, stream
    items = stream.load()
    scans, convs = [], {"FILE_NO": 0, "NAME": 0}
    for it in items:
        with egress.record() as bodies:
            shadow.draft(it, 0, G43)
        s = [egress.scan(b, names_of(it["case"])) for b in bodies]
        scans += s
        for k in convs:
            convs[k] += any(k in x for x in s)
    return {"arm": "released", "conversations": len(items),
            "egress": egress.summarise(scans),
            "conversations_with": convs}


def main():
    out = {"released": released_baseline()}
    print(out["released"], flush=True)
    for arm in ("bound", "minimal"):
        for s in (0, 1):
            r = run_arm(arm, s)
            out[f"{arm}/{s}"] = r
            print(arm, s, r["pass_guard"], r["egress"],
                  r["conversations_with"], r["tokens"], flush=True)
    (HERE / "desk_min_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
