"""Shadow mode on the live-like stream (Chapter 43).

The desk as Chapter 42 released it (prompt v2, the handoff guard,
grok-4.3 at temperature 0.7) drafts an answer to every stream
question. Nothing it writes reaches a client; in the pilot the
preparer's reply is what goes out, and the draft is scored against it.
Here the preparer's reply is the engine gold.

Arms: deployed (grok-4.3) samples 0 and 1; and the Chapter 42
runner-up (v2 + guard on grok-4.20) sample 0, for the comparison of
offline and online gaps.
Writes shadow_results.json. Cached; LEVY_BACKEND=replay forbids calls.
Run: python3 -m chapters.ch43_online_eval.shadow
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from levy.llm import xai_tools
from chapters.ch38_eval_foundations import desk
from chapters.ch43_online_eval import stream
from chapters.ch43_online_eval.checks43 import score
from chapters.ch43_online_eval.review43 import apply

HERE = Path(__file__).parent
G43 = "grok-4.3"
ARMS = [("deployed", 0, G43), ("deployed", 1, G43),
        ("g420", 0, xai_tools.MODEL)]


def draft(item, sample, model, system=desk.SYSTEM_V2):
    user = f"Client file {item['case']}.\n\n{item['q']}"
    t = xai_tools.run(system, user, desk.TOOLS, desk.FNS,
                      task_id=item["id"], temperature=0.7,
                      sample=sample, model=model)
    desk.guard_handoff(t, item["case"])
    return t


def run_arm(items, sample, model, system=desk.SYSTEM_V2):
    with ThreadPoolExecutor(6) as ex:
        traces = list(ex.map(lambda i: draft(i, sample, model, system),
                             items))
    rows = []
    for it, t in zip(items, traces):
        r = score(it, t)
        r.update(id=it["id"], kind=it["kind"], style=it["style"],
                 final=t.final, tools=t.tools_used(),
                 guard=bool(t.labels.get("guard_handoff")),
                 tokens=t.tokens())
        rows.append(r)
    return rows


def main():
    items = stream.load()
    out = []
    for arm, s, model in ARMS:
        rows = run_arm(items, s, model)
        rev = apply(arm, s, rows)
        out.append({"arm": arm, "sample": s, "model": model,
                    "review": rev, "rows": rows})
        print(arm, s, sum(r["pass"] for r in rows), flush=True)
    (HERE / "shadow_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
