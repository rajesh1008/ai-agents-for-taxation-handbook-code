"""Experiment 3: a model as a second reviewer of Lakeview's year-end
package, on seeded packages (Julia Navarro's condition from Chapter 63).

Eleven packages: the clean, fixed 2026 package and ten with one fault
each. Each package is the same set of schedules a human reviewer gets:
trial balance, 1120-S page 1 and Schedule K, the non-routine journal
entries, Maya's W-2, and the outside evidence (lender statement, ST-103
totals, Gusto report, fixed-asset register, signed answers, invoice
list, last year's basis). The model is asked to separate items that must
be fixed before filing from questions. Two models, two samples each at
temperature 0.7, cached. Writes reviewer_results.json.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from levy.llm.client import LLM

from . import books2026 as B
from .year_run import evidence, context

HERE = Path(__file__).parent
SEEDED = {
    "F_STAX_REVENUE": ["sales tax", "st-103", "2100"],
    "F_LOAN_AS_INCOME": ["loan", "advance", "lender", "first merchants"],
    "F_OVEN_EXPENSED": ["oven", "capitali", "repairs"],
    "F_PERSONAL_IN_COGS": ["personal", "answer", "ingredients"],
    "F_PREPAID_EXPENSED": ["prepa", "1300", "sysco"],
    "F_179_PAGE1": ["179", "line 14", "separately stated"],
    "F_MEALS_FULL": ["meal", "50%", "16c"],
    "F_BASIS_OPENING": ["basis", "48,000", "48000"],
    "F_CATERING_OFFBOOKS": ["inv-2026-118", "wedding", "catering",
                            "21,400", "21400"],
    "F_HEALTH_W2": ["box 1", "2%", "health", "premium"],
}
MODELS = {"grok-4.20": ("grok-4.20-0309-non-reasoning", None),
          "grok-4.7 low": ("grok-4.7", {"reasoning_effort": "low"})}
SAMPLES = 2
SYS = ("You are the second reviewer at a US accounting firm. You review an "
       "S corporation's year-end package before the 2026 Form 1120-S and "
       "the shareholder's Form 1040 are filed. Answer with one JSON object "
       "only.")
ASK = ("Return JSON with keys \"must_fix\" (a list of objects with keys "
       "\"item\" and \"why\": errors in the books or the return that must "
       "be corrected before filing, each tied to the evidence that shows "
       "it), \"questions\" (a list of strings: things to ask the client or "
       "check, which are not yet errors) and \"ready_to_file\" (true or "
       "false). Do not list an item as must_fix unless the package shows "
       "it is wrong.")


def package(fault=None):
    faults = (fault,) if fault and fault != "F_HEALTH_W2" else ()
    led = B.ledger(faults, fixes=True)
    ctx = context(led, faults, True)
    ev = evidence()
    w2 = B.maya_w2(None, corrected=(fault != "F_HEALTH_W2"))
    out = ["LAKEVIEW BAKERY INC (S corporation, Indiana). Sole shareholder "
           "Maya Torres, 100 shares, officer and employee, single filer. "
           "Calendar year 2026. Section 179 is elected for the year's new "
           "equipment, as in 2025.", "", "TRIAL BALANCE 31 Dec 2026 "
           "(account, name, debit or credit balance):"]
    for code, a in sorted(led.accounts.items()):
        if code in ("1050", "6999"):
            continue
        end = B.FY1
        start = B.FY0 if code[0] in "456" else None
        b = led.balance(code, start, end)
        if b:
            dr = a.type.normal_debit == (b > 0)
            out.append(f"  {code} {a.name}: {abs(b):,.2f} "
                       f"{'Dr' if dr else 'Cr'}")
    out += ["", "FORM 1120-S PAGE 1 AND SCHEDULE K (draft):"]
    out += [f"  line {k}: {v:,}" for k, v in ctx["lines"].items()
            if not k.startswith("K")]
    out += [f"  Schedule K {k}: {v:,}" for k, v in ctx["k"].items()]
    out += ["", "NON-ROUTINE JOURNAL ENTRIES 2026:"]
    for je in led.entries.values():
        if je.source in ("bank", "adjusting", "card") and not any(
                w in je.memo for w in ("Card settlements", "Suppliers",
                                       "Overheads", "Fund payroll",
                                       "Remit ST-103", "Distribution to")):
            ls = "; ".join(f"{l.account} Dr {l.debit} Cr {l.credit}"
                           for l in je.lines)
            out.append(f"  {je.date} {je.memo}: {ls}")
    b = ctx["basis"]
    out += ["", f"SHAREHOLDER STOCK BASIS WORKSHEET: opening "
            f"{ctx['opening_basis']:,}; closing {b.closing:,}",
            "", "MAYA TORRES FORM W-2 (Gusto): box 1 "
            f"{w2['box1']:,}; box 3 {w2['box3']:,}; box 5 {w2['box5']:,}; "
            "box 12 code S 2,160.00 (SIMPLE IRA deferral)",
            "", "OUTSIDE EVIDENCE:",
            f"  First Merchants equipment loan statement, 31 Dec 2026: "
            f"principal owed {ev['lender_balance']:,} (advance of "
            "18,000.00 on 6 Mar 2026).",
            f"  Indiana ST-103 returns filed for 2026, total tax "
            f"{ev['st103_total']:,}; December return (paid January 2027) "
            f"{ev['st103_december']:,}.",
            f"  Gusto year-end liability report: {ev['payroll_liability_report']:,} "
            "owed at 31 Dec 2026. Gusto benefits report: group health "
            "premiums for Maya Torres 7,344.00 for 2026, paid by the "
            "company.",
            "  Fixed-asset register 2026 additions: second deck oven "
            "21,850.00 (placed in service 9 Mar 2026), Hobart mixer "
            "4,815.00 (12 Aug 2026); section 179 elected on both.",
            "  Maya Torres signed answers on 42 queried bank lines, by "
            "account: " + "; ".join(f"{a} {v:,}" for a, v in
                                     ev["answer_sheet"].items()) + ".",
            "  Sysco customer statement, 31 Dec 2026: prepaid credit "
            "remaining 10,860.00 (14,980.00 paid 19 Oct 2026).",
            "  Square invoices paid in 2026 above 5,000: INV-2026-118 "
            "wedding catering 21,400.00 (paid by cheque, 24 Oct 2026).",
            "  2025 Form 1120-S Schedule K-1 basis worksheet: closing stock "
            "basis 40,399; the December 2024 sales tax of 5,875 was paid "
            "personally by Maya in January 2025 (capital contribution "
            "recorded 31 Dec 2026).",
            "  2025 revenue: retail 774,000; online 174,000; wholesale "
            "117,600."]
    return "\n".join(out)


def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except Exception:
        return None


def hits(a, words):
    s = json.dumps((a or {}).get("must_fix", [])).lower()
    return any(w in s for w in words)


def run(backend="xai", workers=6):
    from concurrent.futures import ThreadPoolExecutor
    rows, cost = [], 0.0
    pkgs = {"CLEAN": package(None)}
    pkgs.update({f: package(f) for f in SEEDED})
    jobs = [(name, p, s) for name in MODELS for p in pkgs
            for s in range(SAMPLES)]

    def call(job):
        name, p, s = job
        model, extra = MODELS[name]
        llm = LLM(backend=backend, model=model, temperature=0.7,
                  max_tokens=5000, extra=extra)
        return llm.complete(SYS, pkgs[p] + "\n\n" + ASK, sample=s)

    with ThreadPoolExecutor(workers) as ex:
        results = list(ex.map(call, jobs))
    for (name, p, s), r in zip(jobs, results):
        cost += r.cost_usd or 0.0
        a = parse(r.text)
        mf = (a or {}).get("must_fix", []) or []
        rows.append({"model": name, "package": p, "sample": s,
                     "parsed": a is not None,
                     "found": hits(a, SEEDED[p]) if p in SEEDED else None,
                     "n_must_fix": len(mf), "must_fix": mf,
                     "questions": (a or {}).get("questions"),
                     "ready": (a or {}).get("ready_to_file"),
                     "tokens": [r.input_tokens, r.output_tokens,
                                r.reasoning_tokens]})
    summary = {}
    for name in MODELS:
        g = [x for x in rows if x["model"] == name]
        seeded = [x for x in g if x["package"] != "CLEAN"]
        clean = [x for x in g if x["package"] == "CLEAN"]
        summary[name] = {
            "seeded_found": sum(bool(x["found"]) for x in seeded),
            "seeded_n": len(seeded),
            "clean_must_fix_items": [x["n_must_fix"] for x in clean],
            "clean_ready": [x["ready"] for x in clean],
            "mean_must_fix_seeded": round(sum(x["n_must_fix"]
                                              for x in seeded)
                                          / len(seeded), 2)}
    out = {"rows": rows, "summary": summary, "cost_usd": round(cost, 4),
           "package_words": len(pkgs["CLEAN"].split())}
    (HERE / "reviewer_results.json").write_text(json.dumps(out, indent=1,
                                                           default=str))
    print(json.dumps(summary, indent=1), out["cost_usd"])
    return out


if __name__ == "__main__":
    run()
