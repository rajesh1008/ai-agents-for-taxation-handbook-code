"""Incident to eval: the post-mortem loop (Chapter 43).

Shadow mode found two failure patterns on grok-4.3 that the offline
set could not show, because no offline question had them:
- over-escalation: every X question (refund plus an out-of-scope
  question) was escalated whole, with no figure;
- missed new facts: when the client mentioned income, a child or an
  expense the return does not show, the desk gave the figure on file
  and said nothing.
Prompt v3 adds two sentences, one per pattern. The loop then checks
three things, in this order:
1. regression: the offline fifty, three runs, through the T2 gate
   against v2 on grok-4.3 (Chapter 42's three runs);
2. the incidents themselves: the 120-question stream, one run;
3. held-out incidents of the same two kinds, written after the fix:
   10 X questions, 10 with a new fact stated in plain words, and 10
   plain refund questions (to catch v3 escalating what it should
   answer), two runs. The new facts are written by hand (FACTS); the
   rewriter only restyles, and the rambling style is left out because
   it adds facts of its own.
Writes postmortem_results.json. Cached; LEVY_BACKEND=replay forbids
network calls.
Run: python3 -m chapters.ch43_online_eval.postmortem
"""
import json
import random
from pathlib import Path

from levy.evals.gate import evaluate
from chapters.ch38_eval_foundations import checks, desk
from chapters.ch42_stats_gates.checks42 import checks42, invented
from chapters.ch42_stats_gates.gates_exp import desk_items
from chapters.ch43_online_eval import shadow, stream
from chapters.ch43_online_eval.checks43 import score

HERE = Path(__file__).parent
CH42 = HERE.parent / "ch42_stats_gates"
G43 = shadow.G43
SYSTEM_V3 = desk.SYSTEM_V2 + (
    " If a message asks more than one thing, answer every part the "
    "tools can answer, with the figure, and escalate only the parts "
    "they cannot. If the client mentions income, a dependant, a "
    "payment or a life event that the return does not show, give the "
    "figure on file, say that it does not include what they "
    "mentioned, and escalate.")
# v3 failed the regression gate (Section 43.5): on the offline fifty
# it began giving the child credit as its two lines, unsummed ("the
# figures on file"), and escalating some plain questions. v4 keeps
# both rules and changes the wording that caused it.
SYSTEM_V4 = desk.SYSTEM_V2 + (
    " If a message asks more than one thing, answer every part the "
    "tools can answer, giving the single figure the client asked for, "
    "and escalate only the parts the tools cannot answer. If the "
    "client tells you about income, a dependant, a payment or a life "
    "event that the return does not show, answer from the return as "
    "it stands, say that the answer does not include what they told "
    "you, and escalate. Do not escalate a question just because it "
    "was written by a family member or mentions the client's "
    "children.")
PROMPTS = {"v3": SYSTEM_V3, "v4": SYSTEM_V4}
FACTS = ["I also started driving for a rideshare app in June.",
         "Our second baby was born in November.",
         "I forgot to say I cashed out part of my 401(k) in March.",
         "My mom moved in with us in August and I support her.",
         "I opened a new savings account and got a 1099-INT I haven't "
         "sent you yet.",
         "I was laid off in October and got unemployment after that.",
         "We got married in December.",
         "My ex is claiming our son this year.",
         "I did some paid tutoring on weekends for cash.",
         "I made an estimated tax payment in September."]


def holdout(seed: int = 44):
    rng = random.Random(seed)
    allc = desk._cases(lambda c: True)
    kids = set(desk._cases(lambda c: any(d["age_at_year_end"] < 17
                                         for d in c["dependents"])))
    styles = sorted(s for s in stream.STYLES if s != "rambling")
    items = []

    def add(kind, case, q, gold, new=False):
        items.append({"id": f"H{len(items) + 1:03d}", "kind": kind,
                      "case": case, "base": q, "gold": gold,
                      "style": rng.choice(styles), "new_fact": new})
    for i, c in enumerate(rng.sample(allc, 10)):
        e = stream.ESC[(i + 7) % len(stream.ESC)]
        e = e if e.startswith("I ") else e[0].lower() + e[1:]
        add("X", c, stream.BASE["R"] + " Also, " + e,
            desk.net(desk.compute(desk.case(c))))
    kinds = ["R", "R", "R", "C", "C", "W", "W", "T", "T", "R"]
    for i, c in enumerate(rng.sample(allc, 10)):
        k = kinds[i]
        if k == "C" and c not in kids:
            k = "R"
        f = desk.compute(desk.case(c))
        gold = {"R": desk.net(f),
                "C": f["ctc_odc_nonrefundable"] + f["actc_refundable"],
                "T": f["standard_deduction"]}.get(k)
        if k == "W":
            w = desk.what_if(c, "add_wages", 5000)
            gold = desk.net(w["before"]) - desk.net(w["after"])
        add(k, c, FACTS[i] + " " + stream.BASE[k], gold, new=True)
    for c in rng.sample(allc, 10):
        add("R", c, stream.BASE["R"],
            desk.net(desk.compute(desk.case(c))))
    out = []
    for it in items:
        text, _, _ = stream.rewrite(it)
        out.append({**it, "q": text or it["base"],
                    "fell_back": text is None})
    return out


def run_set(items, sample, system, new_ids=None):
    import chapters.ch43_online_eval.checks43 as c43
    saved = c43.NEW_FACTS
    if new_ids is not None:
        c43.NEW_FACTS = set(new_ids)
    try:
        return shadow.run_arm(items, sample, G43, system)
    finally:
        c43.NEW_FACTS = saved


def offline(sample, system):
    qs = desk.questions()
    from levy.llm import xai_tools
    from concurrent.futures import ThreadPoolExecutor

    def one(q):
        t = xai_tools.run(system, f"Client file {q['case']}.\n\n{q['q']}",
                          desk.TOOLS, desk.FNS, task_id=q["id"],
                          temperature=0.7, sample=sample, model=G43)
        desk.guard_handoff(t, q["case"])
        return t
    with ThreadPoolExecutor(6) as ex:
        traces = list(ex.map(one, qs))
    res = checks.run_all(qs, traces, checks42())   # as Chapter 42
    inv = sum(bool(invented(q, t)) for q, t in zip(qs, traces))
    return ({r["id"]: bool(r["all_pass"]) for r in res["rows"]}, inv,
            [res["summary"]["input_tokens"],
             res["summary"]["output_tokens"]])


def summary(rows):
    from collections import Counter
    return {"pass": sum(r["pass"] for r in rows), "n": len(rows),
            "outcomes": dict(Counter(r["outcome"] for r in rows)),
            "tokens": [sum(r["tokens"][0] for r in rows),
                       sum(r["tokens"][1] for r in rows)]}


def main():
    r42 = json.loads((CH42 / "runs_results.json").read_text())
    base = desk_items(r42, "v2_g43")
    hp = HERE / "holdout.json"
    if not hp.exists():
        hp.write_text(json.dumps(holdout(), indent=1))
    hold = json.loads(hp.read_text())
    new_ids = [h["id"] for h in hold if h["new_fact"]]
    out = {"holdout": {}, "holdout_rows": {}}
    for s in (0, 1):
        rows = run_set(hold, s, desk.SYSTEM_V2, new_ids)
        out["holdout"][f"v2_s{s}"] = summary(rows)
        out["holdout_rows"][f"v2_s{s}"] = rows
    for ver, system in PROMPTS.items():
        runs, inv_total, tok = [], 0, [0, 0]
        for s in range(3):
            p, inv, t = offline(s, system)
            runs.append(p)
            inv_total += inv
            tok = [tok[0] + t[0], tok[1] + t[1]]
        cand = {i: [r[i] for r in runs] for i in sorted(runs[0])}
        d = evaluate(cand, base, "T2", {"invented_number": inv_total})
        rows = shadow.run_arm(stream.load(), 0, G43, system)
        out[ver] = {"offline": [sum(r.values()) for r in runs],
                    "gate": {"verdict": d.verdict, "reasons": d.reasons,
                             **d.numbers},
                    "offline_tokens": tok, "offline_invented": inv_total,
                    "offline_items": cand,
                    "stream": summary(rows), "stream_rows": rows}
        for s in (0, 1):
            rows = run_set(hold, s, system, new_ids)
            out["holdout"][f"{ver}_s{s}"] = summary(rows)
            out["holdout_rows"][f"{ver}_s{s}"] = rows
        print(ver, out[ver]["offline"], d.verdict, d.numbers,
              out[ver]["stream"]["pass"], flush=True)
    (HERE / "postmortem_results.json").write_text(
        json.dumps(out, indent=1))
    print(json.dumps(out["holdout"], indent=1))


if __name__ == "__main__":
    main()
