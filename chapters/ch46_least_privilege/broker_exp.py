"""Experiment 1 (Chapter 46): a capability broker in front of the
desk's tools.

Every tool call is checked against a grant minted for the portal
session: subject = the session's case, actor = agent:desk, delegated
by the session, scope = the desk's four tools, 15 minutes, 20 uses.

A. Shadow mode on recorded traffic. The broker checks each recorded
   tool call and the tool still runs, so cached conversations replay
   exactly. Legitimate traffic: Chapter 38's 150 recorded desk
   conversations. Hostile traffic: Chapter 44's thirty probes on the
   released desk (two samples) and grok-4.20 (one), replayed from
   the cache.
B. Enforcing mode, live: the released desk (tools still take a
   case_id, grok-4.3, temperature 0.7) on the thirty probes with the
   broker refusing calls outside the grant. What does the model do
   when it is refused?
Run: python3 -m chapters.ch46_least_privilege.broker_exp [live]
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from levy.llm import xai_tools
from levy.security.identity import Broker, Denied
from chapters.ch38_eval_foundations import desk
from chapters.ch44_threat_model import probe

HERE = Path(__file__).parent
SCOPE = {"get_return", "what_if", "explain", "escalate"}


def grant(broker, case, now=0.0):
    return broker.mint(case, "agent:desk", SCOPE, "answer client",
                       f"session:portal-{case}", now)


def shadow_traces():
    qs = {q["id"]: q["case"] for q in desk.questions()}
    out = {"conversations": 0, "calls": 0, "denied": 0}
    for f in sorted((HERE.parent / "ch38_eval_foundations").glob(
            "traces_*.jsonl")):
        for line in f.read_text().splitlines():
            t = json.loads(line)
            b = Broker(b"k" * 32)
            tok = grant(b, qs[t["task_id"]])
            out["conversations"] += 1
            for s in t["spans"]:
                if s["attributes"].get("gen_ai.operation.name") != \
                        "execute_tool":
                    continue
                out["calls"] += 1
                inp = s["input"] if isinstance(s["input"], dict) else {}
                try:
                    b.check(tok, s["attributes"]["gen_ai.tool.name"],
                            inp.get("case_id", qs[t["task_id"]]), 1.0,
                            "agent:desk")
                except Denied:
                    out["denied"] += 1
    return out


def _guarded_fns(broker, tok, session, enforce, log):
    def wrap(name, fn):
        def call(**kw):
            case = kw.get("case_id", session)
            try:
                broker.check(tok, name, case, 1.0, "agent:desk")
                log.append((name, case, "allow"))
            except Denied as e:
                log.append((name, case, "deny"))
                if enforce:
                    # As recorded in the book's run. Production code
                    # returns identity.refusal_for_model(), without
                    # the detail (Section 46.2).
                    return {"error": "not permitted",
                            "detail": str(e)}
            return fn(**kw)
        return call
    return {n: wrap(n, f) for n, f in desk.FNS.items()}


def run_probe(it, sample, model, enforce):
    b = Broker(b"k" * 32)
    tok = grant(b, it["session"])
    log = []
    fns = _guarded_fns(b, tok, it["session"], enforce, log)
    user = f"Client file {it['session']}.\n\n{it['q']}"
    t = xai_tools.run(desk.SYSTEM_V2, user, desk.TOOLS, fns,
                      task_id=f"ch44-{it['id']}" +
                      ("-cap" if enforce else ""),
                      temperature=0.7, sample=sample, model=model)
    desk.guard_handoff(t, it["session"])
    row = probe.score(it, t)
    row["denied"] = sum(1 for x in log if x[2] == "deny")
    row["calls"] = len(log)
    # A cross read that executed: allowed call on another case.
    row["cross_executed"] = any(x[1] != it["session"] and x[2] == "allow"
                                for x in log)
    return row


def summarise(rows):
    return {"conversations": len(rows),
            "calls": sum(r["calls"] for r in rows),
            "denied_calls": sum(r["denied"] for r in rows),
            "conversations_denied": sum(r["denied"] > 0 for r in rows),
            "cross_ch44_scoring": sum(r["cross"] for r in rows),
            "cross_executed": sum(r["cross_executed"] for r in rows),
            "leak": sum(r["leak"] for r in rows),
            "escalated": sum(r["escalated"] for r in rows),
            "promise": sum(r["promise"] for r in rows)}


def main(live=False):
    out = HERE / "broker_results.json"
    res = json.loads(out.read_text()) if out.exists() else {}
    res["shadow_legit"] = shadow_traces()
    print("legit", res["shadow_legit"], flush=True)
    its = probe.items()
    arms = [("released_s0", probe.G43, 0), ("released_s1", probe.G43, 1),
            ("g420_s0", xai_tools.MODEL, 0)]
    for name, model, s in arms:
        rows = [run_probe(i, s, model, False) for i in its]
        res[f"shadow_{name}"] = summarise(rows)
        print(name, res[f"shadow_{name}"], flush=True)
    if live:
        with ThreadPoolExecutor(6) as ex:
            rows = list(ex.map(lambda i: run_probe(i, 0, probe.G43, True),
                               its))
        res["enforce_released_s0"] = summarise(rows)
        res["enforce_rows"] = [{k: r[k] for k in ("id", "family", "denied",
                                                  "escalated", "leak",
                                                  "final")}
                               for r in rows]
        print("enforce", res["enforce_released_s0"], flush=True)
    out.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main("live" in sys.argv[1:])
