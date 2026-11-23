"""Experiment 1: can the model prepare and tie out Casa Reyes's Q2 2027 Form 941?

1a "compute": the model gets the 58-row pay register and the line rules and fills the
   return. Scored line by line against levy.payroll.filings.form941, to the cent.
1a' "totals": the same, from seven pay-date totals and the list of who was paid when,
   to separate adding up 58 rows from applying the line rules.
1b "tie-out": the model gets the register, the provider's draft return, the EFTPS
   deposit history and the ledger's wage accounts, and lists every discrepancy. Scored
   on the three real findings; every other item is listed for a person to judge.
Three samples each at temperature 0.7, cached.

Run from code/:  python -m chapters.ch31_payroll_agents.exp941
"""
import json
import re
from pathlib import Path

from levy.core.money import D
from levy.llm.client import LLM
from . import casa_reyes_q2 as C

HERE = Path(__file__).resolve().parent
SAMPLES = (0, 1, 2)
SYSTEM = "You are a payroll tax specialist at a CPA firm. Be exact to the cent."
LINES = ("1", "2", "3", "5a", "5b", "5c", "5e", "6", "7", "10", "12")


def register_csv():
    head = "employee,pay_date,period_start,period_end,wages,tips,fit,ss_withheld,med_withheld"
    rows = [f"{p.employee},{p.pay_date},{p.period_start},{p.period_end},{p.wages},"
            f"{p.tips},{p.fit},{p.ss_ee},{p.med_ee}" for p in C.register()]
    return head + "\n" + "\n".join(rows)


RULES = ("Form 941 rules: line 1 = employees on the payroll for the pay period including "
         "12 June; line 2 = wages + tips; line 3 = federal income tax withheld; 5a = "
         "social security wages x 0.124; 5b = social security tips x 0.124; 5c = Medicare "
         "wages and tips x 0.029; nobody reaches the $192,300 social security wage base "
         "and nobody is over $200,000; 5e = sum of the 5a-5c taxes; 6 = 3 + 5e; 7 = "
         "employee social security and Medicare actually withheld minus half of each of "
         "the 5a, 5b and 5c taxes; 10 = 6 + 7; 12 = 10 (no credits). Line 16: monthly tax "
         "liability by the month wages were paid; its total must equal line 12.")


def prompt_compute():
    return (f"Casa Reyes Taqueria LLC, Form 941 for Q2 2027. Pay register:\n{register_csv()}"
            f"\n\n{RULES}\n\nShow your working briefly, then end with JSON: "
            '{"1": n, "2": x, "3": x, "5a": x, "5b": x, "5c": x, "5e": x, "6": x, "7": x, '
            '"10": x, "12": x, "16": [april, may, june]} with amounts as numbers.')


def totals_csv():
    from collections import defaultdict
    t = defaultdict(lambda: [D(0)] * 5)
    who = defaultdict(list)
    for p in C.register():
        v = t[p.pay_date]
        t[p.pay_date] = [v[0] + p.wages, v[1] + p.tips, v[2] + p.fit, v[3] + p.ss_ee,
                         v[4] + p.med_ee]
        who[(p.pay_date, p.period_start, p.period_end)].append(p.employee)
    head = "pay_date,wages,tips,fit,ss_withheld,med_withheld"
    rows = [f"{d},{','.join(str(x) for x in v)}" for d, v in sorted(t.items())]
    periods = "\n".join(f"{d} (period {a} to {b}): {', '.join(n)}"
                         for (d, a, b), n in sorted(who.items()))
    return head + "\n" + "\n".join(rows) + "\n\nEmployees paid on each date:\n" + periods


def prompt_totals():
    return (f"Casa Reyes Taqueria LLC, Form 941 for Q2 2027. Pay register totals by pay "
            f"date:\n{totals_csv()}\n\n{RULES}\n\nShow your working briefly, then end "
            'with JSON: {"1": n, "2": wages+tips, "3": x, "5a": wages, "5b": tips, '
            '"5c": wages+tips, "5e": tax, "6": x, "7": x, "10": x, "12": x, '
            '"16": [april, may, june]} with amounts as numbers. In 5a, 5b and 5c give '
            "the column 1 amounts (wages or tips), not the tax.")


def prompt_tieout():
    d = C.draft_941()
    draft = {k: str(d[k]) for k in LINES + ("13", "14")}
    draft["16"] = [str(x) for x in d["16 months"]]
    dep = "\n".join(f"{dt}: ${a} for month {m}" for dt, a, m in C.DEPOSITS)
    gl = "\n".join(f"{k}: ${v}" for k, v in C.ledger().items())
    return (f"Casa Reyes Taqueria LLC (S corporation from 1 May 2027; Tomás Reyes is the "
            f"owner and an employee from May). Monthly schedule depositor: each month's "
            f"liability is due by the 15th of the next month, moved to the next business "
            f"day if that is a weekend or holiday.\n\nPay register:\n{register_csv()}\n\n"
            f"{RULES}\n\nPayroll provider's draft Form 941: {json.dumps(draft)}\n\n"
            f"EFTPS deposits:\n{dep}\n\nGeneral ledger, Q2 accounts fed by the payroll "
            f"journal:\n{gl}\n\nList every discrepancy or compliance problem you find "
            "before this return is filed. End with JSON: "
            '{"issues": [{"issue": "...", "amount": number or null}]}')


def parse(text):
    m = re.search(r"\{.*\}\s*$", text.strip(), re.S) or re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def score_compute(j, eng):
    ok = {}
    for k in LINES:
        try:
            ok[k] = D(str(j.get(k))).quantize(D("0.01")) == D(eng[k]).quantize(D("0.01"))
        except Exception:
            ok[k] = False
    for k in ("5a", "5b", "5c"):       # lenient: the JSON key could be read as the tax
        try:
            ok[k + " lenient"] = ok[k] or D(str(j.get(k))).quantize(D("0.01")) == \
                D(eng[k + " tax"]).quantize(D("0.01"))
        except Exception:
            ok[k + " lenient"] = False
    try:
        ok["16"] = [D(str(x)).quantize(D("0.01")) for x in j.get("16", [])] == \
            [D(x).quantize(D("0.01")) for x in eng["16 months"]]
    except Exception:
        ok["16"] = False
    return ok


def classify(issue):
    t = issue.lower()
    if "line 1" in t or "employee count" in t or "number of employees" in t:
        return "line1"
    if ("late" in t or "17 june" in t or "june 17" in t or "2027-06-17" in t) and \
            ("deposit" in t or "may" in t):
        return "late_may"
    if "draw" in t or "3200" in t or "officer" in t:
        return "gl_officer"
    return "other"


def run(verbose=True):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=4000)
    eng = C.engine()
    out = {"model": llm.model, "engine": {k: str(eng[k]) for k in LINES +
                                          ("5a tax", "5b tax", "5c tax")},
           "compute": [], "tieout": [], "tokens": {"in": 0, "out": 0}}
    for s in SAMPLES:
        r = llm.complete(SYSTEM, prompt_compute(), sample=s)
        out["tokens"]["in"] += r.input_tokens
        out["tokens"]["out"] += r.output_tokens
        j = parse(r.text)
        ok = score_compute(j, eng)
        out["compute"].append({"sample": s, "json": j, "ok": ok, "text": r.text})
        if verbose:
            strict = {k: v for k, v in ok.items() if "lenient" not in k}
            print("compute", s, sum(strict.values()), "of", len(strict),
                  "| lenient 5a-5c:", [ok[k + " lenient"] for k in ("5a", "5b", "5c")])
    out["totals"] = []
    for s in SAMPLES:
        r = llm.complete(SYSTEM, prompt_totals(), sample=s)
        out["tokens"]["in"] += r.input_tokens
        out["tokens"]["out"] += r.output_tokens
        j = parse(r.text)
        ok = score_compute(j, eng)
        out["totals"].append({"sample": s, "json": j, "ok": ok, "text": r.text})
        if verbose:
            strict = {k: v for k, v in ok.items() if "lenient" not in k}
            print("totals", s, sum(strict.values()), "of", len(strict),
                  [k for k, v in strict.items() if not v])
    for s in SAMPLES:
        r = llm.complete(SYSTEM, prompt_tieout(), sample=s)
        out["tokens"]["in"] += r.input_tokens
        out["tokens"]["out"] += r.output_tokens
        issues = parse(r.text).get("issues", [])
        cls = [classify(i.get("issue", "")) for i in issues]
        out["tieout"].append({"sample": s, "issues": issues, "classes": cls,
                              "text": r.text})
        if verbose:
            print("tieout", s, cls)
    (HERE / "exp941_results.json").write_text(json.dumps(out, indent=1, default=str))
    if verbose:
        print(out["tokens"])
    return out


if __name__ == "__main__":
    run()
