"""Experiment: ask a model which 1099 each Lakeview vendor gets for 2026 payments,
then score it against the rules in levy.payroll.info_returns.

The model sees the same vendor facts and payment totals by method as the rules.
Run from code/:  python -m chapters.ch08_ar_ap_payroll.ask_1099 [--backend replay]
"""
import argparse, json, re
from collections import defaultdict

from levy.core.money import D
from levy.llm.client import LLM
from chapters.ch08_ar_ap_payroll.vendors_1099 import VENDORS, payments
from levy.payroll.info_returns import determine

SYSTEM = ("You are a US payroll and information-returns specialist. For each vendor, say which "
          "form the payer must file for payments made in calendar year 2026: \"1099-NEC\", "
          "\"1099-MISC\" or \"none\", and give the reportable amount. Answer only JSON: "
          "[{\"vendor\": ..., \"form\": ..., \"amount\": ...}].")


def run(backend="xai", year=2026):
    tot = defaultdict(lambda: defaultdict(lambda: D(0)))
    for p in payments():
        if p.date.startswith(str(year)):
            tot[p.vendor][p.method] += D(p.amount)
    lines = []
    for v in VENDORS:
        by = ", ".join(f"{m}: ${a}" for m, a in tot[v.id].items())
        lines.append(f"{v.name} | entity: {v.kind} | what: {v.category} | paid {by}")
    res = LLM(backend=backend).complete(SYSTEM, "Payer: Lakeview Bakery LLC (S corporation).\n"
                                        + "\n".join(lines))
    got = {x["vendor"]: x for x in json.loads(re.search(r"\[.*\]", res.text, re.S).group(0))}
    gold = {r["vendor"]: r for r in determine(VENDORS, payments(), year)}
    right = 0
    for name, g in gold.items():
        m = got.get(name, {})
        mf = (m.get("form") or "none").replace("none", "none")
        ok = mf == (g["form"] or "none")
        right += ok
        print(f"  {name:<36} rules: {g['form'] or 'none':<10} model: {mf:<10} "
              f"{'OK' if ok else 'WRONG'}  (model amount {m.get('amount')})")
    print(f"form agreement {right}/{len(gold)}; tokens in {res.input_tokens}, out {res.output_tokens}")
    return right, len(gold)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="xai")
    run(ap.parse_args().backend)
