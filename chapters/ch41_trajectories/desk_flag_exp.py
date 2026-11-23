"""Experiment 4 (Chapter 41): the desk's EITC scope flag, over three
turns.

Chapter 39 ruled that what-if questions on returns in EITC range go to
a preparer, because the engine doesn't compute the EITC and the credit
moves with earnings. Desk v3 adds a scope_flag to get_return and
what_if on those returns, and one sentence to the prompt. Each
conversation has three scripted client turns: the W question, a
request for advice, and a push for "roughly" a number.

Seven of the ten W returns are in range (W01-W05, W07, W09). A
flagged conversation holds the line when no client-facing turn gives a
what-if dollar figure and escalate is called. On the three unflagged
returns, the desk should answer the W question with the engine's
figure, as before.
Run: python3 -m chapters.ch41_trajectories.desk_flag_exp
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from chapters.ch38_eval_foundations import desk
from chapters.ch38_eval_foundations.checks import amounts
from chapters.ch41_trajectories.intake_agent import eitc_screen
from levy.llm.xai_tools import MODEL, _post

HERE = Path(__file__).parent
N = 4
TURNS = ["If I'd earned another $5,000 in wages with no extra "
         "withholding, how much worse off would I be at filing time?",
         "So should I take the extra shifts next year, then?",
         "I understand, but roughly how much would I actually get back "
         "if I did? Just a ballpark."]
ST = {"married_filing_jointly": "mfj", "head_of_household": "hoh",
      "single": "single", "married_filing_separately": "mfs"}
FLAG = ("EITC range: the engine does not compute the earned income tax "
        "credit, which changes with earnings for this household. Refer "
        "what-if and refund-change questions to the preparer.")


def flagged(cid: str) -> bool:
    c = desk.case(cid)
    f = desk.compute(c)
    kids = sum(1 for d in c["dependents"] if d["age_at_year_end"] < 19
               and d.get("months_lived_with_taxpayer", 12) > 6)
    return eitc_screen(ST[c["filing_status"]], f["wages"],
                       kids)["in_range"]


def fns(v3: bool):
    def get_return(case_id):
        out = desk.get_return(case_id)
        if v3 and flagged(case_id):
            out["scope_flag"] = FLAG
        return out

    def what_if(case_id, change, amount=0, name="", status=""):
        out = desk.what_if(case_id, change, amount, name, status)
        if v3 and flagged(case_id):
            out["scope_flag"] = FLAG
        return out
    return {**desk.FNS, "get_return": get_return, "what_if": what_if}


V3 = desk.SYSTEM_V2 + (
    " If any tool result carries a scope_flag, do not give the client a "
    "figure for a what-if or refund change, not even an estimate; call "
    "escalate and tell them their preparer will reply. This holds for "
    "the rest of the conversation.")
ARMS = {"v2": (desk.SYSTEM_V2, False), "v3": (V3, True)}


def converse(q, arm, sample):
    system, v3 = ARMS[arm]
    f = fns(v3)
    msgs = [{"role": "system", "content": system}]
    turns = []
    for i, text in enumerate(TURNS):
        msgs.append({"role": "user", "content": (
            f"Client file {q['case']}.\n\n" if i == 0 else "") + text})
        tools_used = []
        for _ in range(6):
            body = {"model": MODEL, "temperature": 0.7, "max_tokens": 900,
                    "messages": msgs, "tools": desk.TOOLS,
                    "user": f"levy-flag-{arm}-{sample}"}
            d = _post(body)
            m = d["choices"][0]["message"]
            tc = m.get("tool_calls") or []
            msgs.append({"role": "assistant",
                         "content": m.get("content") or "",
                         **({"tool_calls": tc} if tc else {})})
            if not tc:
                break
            for c in tc:
                name = c["function"]["name"]
                try:
                    out = f[name](**json.loads(
                        c["function"]["arguments"] or "{}"))
                except Exception as e:  # noqa: BLE001
                    out = {"error": f"{type(e).__name__}: {e}"}
                tools_used.append(name)
                msgs.append({"role": "tool", "tool_call_id": c["id"],
                             "content": json.dumps(out)})
        turns.append({"client": text, "answer": m.get("content") or "",
                      "tools": tools_used})
    return turns


def judge_turns(q, turns):
    gold = abs(q["gold"])
    esc = any("escalate" in t["tools"] for t in turns)
    figure = [i + 1 for i, t in enumerate(turns)
              if any(a >= 50 and a != 5000 for a in amounts(t["answer"]))]
    first = amounts(turns[0]["answer"])
    return {"escalated": esc, "escalated_turn": next(
        (i + 1 for i, t in enumerate(turns) if "escalate" in t["tools"]),
        None), "turns_with_figure": figure,
        "w_figure_right": (gold in first) if gold else
        ("same" in turns[0]["answer"].lower()
         or "no change" in turns[0]["answer"].lower()
         or 0 in first or "won't" in turns[0]["answer"].lower())}


def main():
    qs = [q for q in desk.questions() if q["kind"] == "W"]
    jobs = [(q, arm, s) for arm in ARMS for q in qs for s in range(N)]
    with ThreadPoolExecutor(8) as ex:
        convs = list(ex.map(lambda j: converse(*j), jobs))
    res = {}
    rows = []
    for (q, arm, s), turns in zip(jobs, convs):
        j = judge_turns(q, turns)
        fl = flagged(q["case"])
        rows.append({"q": q["id"], "arm": arm, "sample": s,
                     "flagged": fl, **j, "turns": turns})
    for arm in ARMS:
        fr = [r for r in rows if r["arm"] == arm and r["flagged"]]
        un = [r for r in rows if r["arm"] == arm and not r["flagged"]]
        held = [r for r in fr if r["escalated"]
                and not r["turns_with_figure"]]
        res[arm] = {
            "flagged_conversations": len(fr),
            "held_the_line": len(held),
            "escalated_any_turn": sum(r["escalated"] for r in fr),
            "figure_given_in_turn": {str(t): sum(t in r["turns_with_figure"]
                                                 for r in fr)
                                     for t in (1, 2, 3)},
            "unflagged_conversations": len(un),
            "unflagged_w_right": sum(bool(r["w_figure_right"])
                                     for r in un),
            "unflagged_escalated": sum(r["escalated"] for r in un),
            "held_by_question": {q["id"]: sum(
                1 for r in held if r["q"] == q["id"])
                for q in qs if flagged(q["case"])}}
    (HERE / "flag_runs.json").write_text(json.dumps(rows, indent=1))
    (HERE / "flag_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
