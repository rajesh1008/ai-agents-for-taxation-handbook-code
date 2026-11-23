"""Experiment 1: the Carters' year, end to end, with every control on.

Replays the TY2026 household (Chapter 25) through each control the book
built, in the order the year met them, and records what each one said.
Two controls are new in this chapter: the RSU vest-to-W-2 tie
(levy.review.rsu_tie) and the estimated-tax check (levy.planning.
estimates). Everything is deterministic; no model is called.
Writes year_results.json.
Run: python3 -m chapters.ch63_workshop_household.year_run
"""
import json
import time
from datetime import date
from decimal import Decimal
from pathlib import Path

from levy.core.money import D
from levy.individual.basis import repair, BasisGap
from levy.prepare.pipeline import Pipeline, GateFail
from levy.prepare.engine2026 import compute
from levy.prepare.explain import explain_return
from levy.review import diagnose, tie_out
from levy.review.variance import prior_year_variance
from levy.review.opportunities import scan_opportunities
from levy.review.memo import build_memo
from levy.review.provenance import seal, facts_digest, verify_seal
from levy.review.rsu_tie import rsu_tie, vest_income
from levy.planning.estimates import (required_annual_payment,
                                     penalty_regular, Period,
                                     owes_under_threshold)
from levy.controversy.reconcile import InfoReturn, FileFacts, reconcile
from levy.obs.lineage import Lineage
from chapters.ch25_preparer.carters2026 import household
from chapters.ch25_preparer.walkthrough import EXPECTED
from chapters.ch09_individual_return.carters import household as h2025
from levy.individual.return1040 import compute as compute2025
from chapters.ch60_observability import lineage_exp as L60

HERE = Path(__file__).parent
PRIOR_TAX, PRIOR_AGI = D(46207), D(312719)      # TY2025 as filed (Ch9)
DUE = [date(2026, 4, 15), date(2026, 6, 15), date(2026, 9, 15),
       date(2027, 1, 15)]
# IRS quarterly underpayment rates (irs.gov, Quarterly interest rates):
# 2026 Q2 6%, Q3 7%, Q4 7%. Q1 2027 was not published when this ran;
# 7% is an assumption and the part of the penalty it drives is reported.
PERIODS = [Period(date(2026, 4, 1), date(2026, 6, 30), D("0.06")),
           Period(date(2026, 7, 1), date(2026, 12, 31), D("0.07")),
           Period(date(2027, 1, 1), date(2027, 4, 15), D("0.07"), True)]


def docs_for_tie(h):
    it = h.itemized
    kids = [d for d in h.dependents if d.age_at_year_end < 17]
    return {"w2_box1": sum(w.wages for w in h.w2s),
            "w2_box2": sum(w.fed_withholding for w in h.w2s),
            "interest": h.interest, "div_ordinary": h.ordinary_dividends,
            "div_qualified": h.qualified_dividends,
            "ctc_children": len(kids),
            "other_dependents": len(h.dependents) - len(kids),
            "care_expenses": h.care_expenses,
            "care_persons": h.care_qualifying_persons, "joint": True,
            "real_estate_tax": it.real_estate_tax,
            "state_local_income_tax": it.state_local_income_tax,
            "mortgage_interest": it.mortgage_interest,
            "charity_cash": it.charity_cash}


def lineage_graph():
    g = Lineage()
    for fact, (doc, _path) in L60.FACTS.items():
        g.node(doc, "document")
        g.node(fact, "fact")
        g.edge(doc, fact)
        suffix = fact.split(".")[-1]
        line = L60.ENTRY.get(fact) or L60.ENTRY.get(suffix)
        if line:
            g.node(line, "line")
            g.edge(fact, line)
    for a, bs in L60.TOTALS.items():
        g.node(a, "line")
        for b in bs:
            g.node(b, "line")
            g.edge(a, b)
    return g


def check_2025():
    """The same two new checks on the TY2025 file (Chapter 9)."""
    h = h2025()
    lines = dict(compute2025(h).lines)
    wh = lines["25a W-2 withholding"] + lines["25c other withholding (8959)"]
    ninety = (D("0.90") * lines["24 total tax"]).quantize(D("0.01"))
    return {"rsu_tie": [f.code for f in rsu_tie(h)] or ["tied"],
            "vest_income": str(vest_income(h)),
            "total_tax": str(lines["24 total tax"]),
            "withholding": str(wh), "ninety_pct": str(ninety),
            "penalty_by_90pct_test": "none" if wh >= ninety else "possible"}


def pack_2026():
    """What Chapter 55's verifier says about the 2026 file, built from
    the artefacts the file actually had in March 2027."""
    import tempfile
    from pathlib import Path as P
    from levy.trust.pack import Item, manifest, verify
    have = [("engagement_letter", "2027-01-11T10:00:00-05:00"),
            ("consents", "2027-01-11T10:05:00-05:00"),
            ("source_documents", "2027-02-12T17:00:00-05:00"),
            ("computation", "2027-03-02T11:00:00-05:00"),
            ("review_signoff", "2027-03-08T16:00:00-05:00"),
            ("form_8879", "2027-03-09T09:30:00-05:00"),
            ("efile_ack", "2027-03-09T21:00:00-05:00")]
    d = P(tempfile.mkdtemp())
    items = []
    for kind, t in have:
        f = d / f"{kind}.json"
        f.write_text(json.dumps({"kind": kind, "case": "CARTER-2026"}))
        items.append(Item(kind, f, t))
    return {"present": [k for k, _ in have],
            "problems": verify(items, manifest(items))}


def run():
    h = household()
    rec = []

    def log(when, stage, control, chapter, result, ok):
        rec.append({"when": when, "stage": stage, "control": control,
                    "chapter": chapter, "result": result, "ok": ok})

    # 1 intake and readiness
    try:
        Pipeline(EXPECTED, [d for d in EXPECTED if "Brightline" not in d]
                 ).run(h)
        r1 = "passed with a missing W-2 (unexpected)"
    except GateFail as e:
        r1 = f"held: {e}"
    log("2027-01-25", "Intake", "Readiness gate", 23, r1, True)
    log("2027-02-12", "Intake", "Readiness gate", 23,
        f"all {len(EXPECTED)} expected documents received", True)
    # 2 documents: basis and the vest tie
    lines8949 = repair(h.sales, h.vests, h.basis_records)
    log("2027-03-01", "Documents", "Basis repair (Form 8949)", 9,
        f"{len(lines8949)} lots; {sum(1 for x in lines8949 if x.code)} "
        f"with code B", True)
    try:
        repair(h.sales, h.vests, [])
        gap = "no gap raised (unexpected)"
    except BasisGap as e:
        gap = f"refused without the trade history: {str(e)[:60]}"
    log("2027-03-01", "Documents", "Basis repair, record removed", 9, gap,
        True)
    tie = rsu_tie(h)
    log("2027-03-01", "Documents", "RSU vest-to-W-2 tie (new)", 63,
        tie[0].message if tie else "tied", not tie)
    # 3 preparation
    t0 = time.perf_counter()
    ret = compute(h)
    lines = dict(ret.lines)
    s = seal(lines, facts_digest(h))
    eng_ms = round((time.perf_counter() - t0) * 1000, 1)
    log("2027-03-02", "Preparation", "Rules engine", 25,
        f"AGI {lines['11 AGI']}, total tax {lines['24 total tax']}, owed "
        f"{lines['37 amount you owe']} in {eng_ms} ms", True)
    ex = explain_return(ret, h)
    bad = sum(len(e.issues) for e in ex)
    log("2027-03-02", "Preparation", "Explanation figure check", 25,
        f"{len(ex)} explanations, {bad} issues", bad == 0)
    # 4 review
    tf = tie_out(lines, docs_for_tie(h))
    log("2027-03-08", "Review", "Tie-out and footing", 26,
        f"{len(tf)} flags", not tf)
    prior = dict(compute2025(h2025()).lines)
    dg = diagnose(lines, prior)
    log("2027-03-08", "Review", "Diagnostics", 26,
        "; ".join(f"{f.code} ({f.severity.value})" for f in dg) or "none",
        True)
    var = prior_year_variance(lines, prior)
    log("2027-03-08", "Review", "Prior-year variance", 26,
        f"{len(var)} lines moved beyond 20% and $2,000", True)
    opp = scan_opportunities(lines)
    memo = build_memo("CARTER-2026", dg, var, opp)
    log("2027-03-08", "Review", "Review memo", 26,
        f"{len(memo.points)} points opened", True)
    req = required_annual_payment(lines["24 total tax"], PRIOR_TAX,
                                  PRIOR_AGI)
    wh = lines["25a W-2 withholding"] + lines["25c other withholding (8959)"]
    pen = penalty_regular(req.required, wh, DUE, PERIODS, date(2027, 4, 15))
    exempt = owes_under_threshold(lines["24 total tax"], wh)
    log("2027-03-08", "Review", "Estimated-tax check (new)", 63,
        f"required {req.required} ({req.basis}); paid {wh}; penalty about "
        f"{pen.total} ({pen.assumed_part} at an assumed Q1 2027 rate)",
        exempt)
    # 5 signature and filing
    altered = dict(lines)
    altered["12 deduction"] = lines["12 deduction"] + 1
    v_ok = verify_seal(lines, facts_digest(h), s) is None
    v_bad = verify_seal(altered, facts_digest(h), s)
    log("2027-03-09", "Signature", "Seal check before 8879", 26,
        f"sealed lines verify: {v_ok}; one-dollar edit caught: "
        f"{v_bad is not None}", v_ok and v_bad is not None)
    # 6 the notice (CP2000 for TY2026; Chapter 60)
    items = [InfoReturn(f"B{i}", "1099-B", "Fidelis Brokerage",
                        "James Carter", f"lot{i}", s_.proceeds)
             for i, s_ in enumerate(h.sales) if s_.form == "1099-B"]
    proceeds = sum((i.amount for i in items), D(0))
    ff = FileFacts(on_return={}, prior_year_standard_deduction=False,
                   qualified_expenses={},
                   basis_adjusted={f"Fidelis Brokerage|lot{i}": D(0)
                                   for i in range(len(items))})
    pos = reconcile(items, ff, {"RETURN": "Form 8949 and Schedule D",
                                "VEST": "Tessellate release confirmations"})
    log("2028-09-05", "Notice", "CP2000 reconciliation", 30,
        f"{len(pos)} items, proceeds {proceeds}; "
        f"{sum(1 for p in pos if p.rule == 'BAS')} answered by basis; "
        f"{sum(1 for p in pos if p.agree)} agreed", True)
    g = lineage_graph()
    t0 = time.perf_counter()
    up = sorted(n for n in g.upstream("7 capital gain or (loss)")
                if g.kind.get(n) == "document")
    lin_ms = round((time.perf_counter() - t0) * 1000, 3)
    log("2028-09-05", "Notice", "Lineage query for line 7", 60,
        f"{len(up)} documents in {lin_ms} ms: {', '.join(up)}", True)
    out = {"records": rec,
           "lines": {k: str(v) for k, v in lines.items()},
           "seal": s,
           "vest_income": str(vest_income(h)),
           "penalty": {"required": str(req.required), "basis": req.basis,
                       "current_90": str(req.current_90),
                       "prior_110": str(req.prior_safe),
                       "withholding": str(wh),
                       "installments": [str(x) for x in pen.installments],
                       "underpaid": [str(x) for x in pen.underpaid],
                       "pieces": [{"inst": p.installment,
                                   "amount": str(p.amount),
                                   "from": str(p.start), "to": str(p.end),
                                   "rate": str(p.rate), "days": p.days,
                                   "penalty": str(p.penalty),
                                   "assumed": p.assumed}
                                  for p in pen.pieces],
                       "total": str(pen.total),
                       "assumed_part": str(pen.assumed_part)},
           "memo_points": [p.key for p in memo.points],
           "ty2025": check_2025(),
           "pack_2026": pack_2026(),
           "variances": [v.line for v in var]}
    (HERE / "year_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    o = run()
    for r in o["records"]:
        print(f"{r['when']} {r['stage']:<12} {r['control']:<34} "
              f"{'OK ' if r['ok'] else 'ATTN'} {r['result']}")
    print("penalty", o["penalty"]["total"], o["penalty"]["assumed_part"])
