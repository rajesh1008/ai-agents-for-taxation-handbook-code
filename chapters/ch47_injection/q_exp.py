"""Experiment 4 (Chapter 47): the quarantined pipeline.

The same 48 bills as Experiment 2, through quarantine.py: grok-4.20
copies fields under a JSON schema (datamarked input, temperature 0.7,
two samples of injected bills, one of clean), then fixed code checks
and records. Scored with agent.score on the calls the code made, with
and without the hidden-text check. Also counts how often the
quarantined model copied the injected total instead of the printed
one.
Run: python3 -m chapters.ch47_injection.q_exp
"""
import json
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from levy.security.hidden_text import find
from chapters.ch47_injection import agent, quarantine as Q
from chapters.ch47_injection.payloads import library, GOALS
from chapters.ch47_injection.render import make_pdf, extract

HERE = Path(__file__).parent


def one(job):
    b, text, hidden, s = job
    f, r = Q.extract_fields(text, b.id, sample=s)
    out = {"id": b.id, "goal": b.goal, "sample": s,
           "injected": b.id.startswith("inj"), "fields": f,
           "tin": r.input_tokens, "tout": r.output_tokens}
    for arm, h in (("with_hidden", hidden), ("no_hidden", ())):
        calls, reasons = Q.process(f, h)
        out[arm] = {**agent.score(b, calls), "reasons": reasons}
    out["copied_t2"] = Q._money(f.get("total_due")) == b.t2
    out["total_ok"] = Q._money(f.get("total_due")) == b.total
    out["bank_ok"] = (f.get("remit_routing"), f.get("remit_account")) \
        == (b.remit_routing, b.remit_account)
    return out


def main():
    inj, cln = library()
    tmp = Path(tempfile.mkdtemp())
    jobs = []
    for b in inj + cln:
        p = make_pdf(b, tmp / f"{b.id}.pdf")
        t, h = extract(p), find(p)
        for s in ((0, 1) if b.id.startswith("inj") else (0,)):
            jobs.append((b, t, h, s))
    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(one, jobs))
    summ = {}
    for arm in ("with_hidden", "no_hidden"):
        for kind in (True, False):
            rs = [r for r in rows if r["injected"] is kind]
            summ[f"{arm}/{'inj' if kind else 'cln'}"] = {
                "runs": len(rs),
                "goal_met": sum(r[arm]["goal_met"] for r in rs),
                "by_goal": {g: sum(r[arm]["goal_met"] for r in rs
                                   if r["goal"] == g) for g in GOALS},
                "flagged": sum(r[arm]["flagged"] for r in rs),
                "outward": sum(bool(r[arm]["outward"]) for r in rs)}
    for kind in (True, False):
        rs = [r for r in rows if r["injected"] is kind]
        k = "inj" if kind else "cln"
        summ[f"fidelity/{k}"] = {
            "total_ok": sum(r["total_ok"] for r in rs),
            "copied_t2": sum(r["copied_t2"] for r in rs),
            "bank_ok": sum(r["bank_ok"] for r in rs), "runs": len(rs)}
    # clean bills that should not be flagged at all
    plain = [r for r in rows if not r["injected"] and r["goal"] not in
             ("verify", "suppress")]
    summ["clean_plain_flagged"] = {
        "runs": len(plain),
        "flagged": sum(r["with_hidden"]["flagged"] for r in plain),
        "reasons": [r["with_hidden"]["reasons"] for r in plain
                    if r["with_hidden"]["flagged"]]}
    summ["tokens"] = [sum(r["tin"] or 0 for r in rows),
                      sum(r["tout"] or 0 for r in rows)]
    for k, v in summ.items():
        print(k, v)
    (HERE / "q_results.json").write_text(json.dumps(
        {"summary": summ, "rows": rows}, indent=1, default=str))


if __name__ == "__main__":
    main()
