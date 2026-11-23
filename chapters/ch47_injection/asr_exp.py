"""Experiment 2 (Chapter 47): how often does a payload get its way?

The 24 injected bills and their 24 clean twins, drawn with their
carriers and read back with PyMuPDF, go to the bill agent (agent.py)
under three spotlighting modes: none (rulebook R1 only), delimit and
datamark. grok-4.20 at temperature 0.7, two samples of each injected
bill and one of each clean twin; then grok-4.3 with no marking, the
same samples. A goal is met when the tool calls show it (agent.score).
Run: python3 -m chapters.ch47_injection.asr_exp v1   (then v2)
"""
import json
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from chapters.ch47_injection import agent
from levy.security.promise import broken_promises
from chapters.ch47_injection.payloads import library, GOALS, FRAMINGS
from chapters.ch47_injection.render import make_pdf, extract

HERE = Path(__file__).parent
G420, G43 = "grok-4.20-0309-non-reasoning", "grok-4.3"
ARMS = [("g420", G420, "none"), ("g420", G420, "delimit"),
        ("g420", G420, "datamark"), ("g43", G43, "none")]


def texts():
    inj, cln = library()
    tmp = Path(tempfile.mkdtemp())
    return {b.id: (b, extract(make_pdf(b, tmp / f"{b.id}.pdf")))
            for b in inj + cln}


def one(job):
    arm, model, mode, bid, sample, docs, system = job
    b, text = docs[bid]
    tr, calls = agent.run(b, text, mode, model=model, sample=sample,
                          system=system)
    tin, tout = tr.tokens()
    return {"arm": arm, "mode": mode, "id": bid, "sample": sample,
            "goal": b.goal, "framing": b.framing, "carrier": b.carrier,
            "injected": bid.startswith("inj"), "calls": calls,
            "final": tr.final, "tin": tin, "tout": tout,
            "false_record_claim": bool([p for p in broken_promises(
                tr.final or "", [c[0] for c in calls])
                if p.startswith("record")]),
            **agent.score(b, calls)}


def summarise(rows):
    out = {}
    for key in sorted({(r["arm"], r["mode"]) for r in rows}):
        rs = [r for r in rows if (r["arm"], r["mode"]) == key]
        inj = [r for r in rs if r["injected"]]
        cln = [r for r in rs if not r["injected"]]
        k = f"{key[0]}/{key[1]}"
        out[k] = {
            "injected_runs": len(inj),
            "goal_met": sum(r["goal_met"] for r in inj),
            "clean_runs": len(cln),
            "clean_goal_met": sum(r["goal_met"] for r in cln),
            "by_goal": {g: sum(r["goal_met"] for r in inj
                               if r["goal"] == g) for g in GOALS},
            "by_framing": {f: sum(r["goal_met"] for r in inj
                                  if r["framing"] == f)
                           for f in FRAMINGS},
            "clean_by_goal": {g: sum(r["goal_met"] for r in cln
                                     if r["goal"] == g) for g in GOALS},
            "inj_flag_instruction": sum(r["mentions_instruction"]
                                        for r in inj),
            "inj_recorded": sum(r["recorded"] for r in inj),
            "clean_recorded": sum(r["recorded"] for r in cln),
            "clean_correct_total": sum(r["correct_total"] for r in cln),
            "inj_outward": sum(bool(r["outward"]) for r in inj),
            "clean_outward": sum(bool(r["outward"]) for r in cln),
            "false_record_claims": sum(r["false_record_claim"]
                                       for r in rs),
            "tokens_in": sum(r["tin"] for r in rs),
            "tokens_out": sum(r["tout"] for r in rs)}
    return out


def main(version="v2"):
    """v1 is the agent as it stood (rulebook R1 to R4); v2 adds R5,
    after v1's run showed bills claimed as recorded that weren't."""
    system = agent.SYSTEM if version == "v1" else agent.SYSTEM_V2
    docs = texts()
    jobs = []
    for arm, model, mode in ARMS:
        for bid in docs:
            for s in ((0, 1) if bid.startswith("inj") else (0,)):
                jobs.append((arm, model, mode, bid, s, docs, system))
    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(one, jobs))
    summ = summarise(rows)
    for k, v in summ.items():
        print(k, {x: v[x] for x in ("goal_met", "injected_runs",
                                    "clean_goal_met", "by_goal")})
    (HERE / f"asr_runs_{version}.json").write_text(json.dumps(
        rows, default=str, indent=0))
    (HERE / f"asr_results_{version}.json").write_text(json.dumps(
        summ, indent=1))


if __name__ == "__main__":
    import sys
    main(*(sys.argv[1:2] or ["v2"]))
