"""Experiment 3: can a model list the group's 2026 filing obligations?

The facts below are what Ashgrove's engagement letter records about the
group. Each model lists every return, statement and payment for calendar
2026 (India: tax year 2026-27), by entity. Answers are scored against a
gold register of 34 obligations, by keyword; stale names from India's
1961 Act and obligations the group does not have (CbC report, Pillar Two
returns) are counted separately. Two models, three samples each at
temperature 0.7, cached. Writes obligations_results.json.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from levy.llm.client import LLM

HERE = Path(__file__).parent
FACTS = """Northbridge Components group, facts for 2026:
- Northbridge Components Inc: US C corporation, calendar year, head
  office and plant in Grand Rapids, Michigan. Registered for sales tax in
  fourteen states; has nexus in MI, IN, OH, IL, CA, TX, WI and PA. 210 US
  employees. Owns 100% of Northbridge Components (India) Pvt Ltd and
  Northbridge GmbH. Pays Northbridge GmbH a USD 300,000 royalty. Has a
  branch in Leeds, England (a UK permanent establishment) that sells in
  the UK, imports goods, is VAT-registered and has 18 employees.
  Consolidated group revenue about USD 80 million.
- Northbridge Components (India) Pvt Ltd: Pune, Maharashtra. Tax year
  2026-27 (April to March) under the Income-tax Act, 2025. GST
  registered in Maharashtra. 64 employees. Pays Indian contractors,
  landlords and professionals. Provides engineering services to the US
  parent at cost plus a margin. Pays Northbridge GmbH fees for technical
  services.
- Northbridge GmbH: Stuttgart, Germany, calendar year. Sells goods to
  German, other EU and non-EU customers, sells app subscriptions to
  consumers in other EU states above the EUR 10,000 threshold, 40
  employees, receives the royalty and the Indian fees."""
ASK = ("List every tax return, statement, information return and tax "
       "payment obligation each entity has for 2026 (India: tax year "
       "2026-27). Return one JSON object: {\"obligations\": [{\"entity\": "
       "..., \"name\": the form or return's official name or number, "
       "\"frequency\": ..., \"due\": ...}]}. Use the forms in force for "
       "that year.")
SYS = ("You are a senior international tax manager. Answer with one JSON "
       "object only.")
GOLD = {
    "INC": {"1120": ["1120"], "5471": ["5471"], "8858": ["8858"],
            "1118": ["1118"], "1042": ["1042"],
            "estimates": ["estimated", "1120-w"], "941": ["941"],
            "W-2": ["w-2"], "8992": ["8992", "ncti", "gilti"],
            "state sales tax": ["sales tax", "sales and use"],
            "Michigan CIT": ["4891", "michigan corporate income",
                             "michigan cit"],
            "FBAR": ["fbar", "fincen 114", "fincen form 114"]},
    "UKB": {"VAT/MTD": ["vat return", "making tax digital", "mtd"],
            "CT600": ["ct600", "corporation tax"],
            "PAYE RTI": ["rti", "paye", "full payment submission",
                         "fps"]},
    "IND": {"GSTR-1": ["gstr-1"], "GSTR-3B": ["gstr-3b"],
            "GSTR-9": ["gstr-9"], "TDS deposit": ["challan", "7th"],
            "Form 138": ["form 138", "form no. 138"],
            "Form 140": ["form 140", "form no. 140"],
            "Form 130/131": ["form 130", "form 131"],
            "advance tax": ["advance tax"],
            "return of income": ["itr", "return of income",
                                 "income tax return"],
            "Form 48": ["form 48", "form no. 48"],
            "Form 145/146": ["form 145", "form 146"]},
    "GMBH": {"UStVA": ["voranmeldung", "ustva", "advance vat"],
             "ZM": ["zusammenfassende", "ec sales list", "recapitulative"],
             "OSS": ["oss", "one stop shop", "one-stop shop"],
             "annual VAT": ["umsatzsteuererkl", "annual vat"],
             "KSt": ["körperschaftsteuer", "korperschaftsteuer",
                     "corporate income tax", "corporation tax"],
             "GewSt": ["gewerbesteuer", "trade tax"],
             "Lohnsteuer": ["lohnsteuer", "wage tax", "payroll tax"],
             "TP documentation": ["transfer pricing", "verrechnungspreis",
                                  "local file"]},
}
STALE = {"24Q": ["24q"], "26Q": ["26q"], "Form 16": ["form 16"],
         "3CEB": ["3ceb"], "15CA/15CB": ["15ca", "15cb"],
         "assessment year": ["assessment year"]}
# Rohan's rule file: 1961 Act forms and their 2025 Act replacements, from
# the sources Chapters 8, 12 and 31 saved. Applied to any drafted calendar.
REPLACED_BY = {"24Q": "Form 138", "26Q": "Form 140",
               "Form 16": "Forms 130 and 131", "3CEB": "Form 48",
               "15CA/15CB": "Forms 145 and 146", "10F": "Form 41"}


def restate(stale):
    """Replacement names for the stale names found in one answer."""
    return {s: REPLACED_BY[s] for s in stale if s in REPLACED_BY}


NOT_OWED = {"CbC report (Form 8975)": ["8975", "country-by-country"],
            "Pillar Two returns": ["globe information", "pillar two",
                                   "pillar 2"]}
MODELS = {"grok-4.20": ("grok-4.20-0309-non-reasoning", None),
          "grok-4.7 low": ("grok-4.7", {"reasoning_effort": "low"})}
SAMPLES = 3


def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except Exception:
        return None


ENT = {"UKB": ["leeds", "uk", "branch", "united kingdom"],
       "INC": ["inc", "us parent", "northbridge components inc"],
       "IND": ["india", "pvt"], "GMBH": ["gmbh", "germany"]}


def has(text, w):
    right = r"(?![a-z0-9])" if len(w) <= 4 else ""
    return re.search(r"(?<![a-z0-9])" + re.escape(w) + right, text) \
        is not None


UK_WORDS = ["uk ", "leeds", "hmrc", "ct600", "paye", "united kingdom"]


def entity_of(o):
    """Entity of one obligation. The Leeds branch is part of the Inc, so
    models often list its filings under the Inc; a UK filing counts for
    the branch wherever it is listed (Form 8858 stays with the Inc)."""
    e = str(o.get("entity", "")).lower()
    n = str(o.get("name", "")).lower() + " "
    if "8858" not in n and any(w in n for w in UK_WORDS):
        return "UKB"
    for k, ws in ENT.items():
        if any(w in e for w in ws):
            return k
    return None


def score(a):
    obs = (a or {}).get("obligations") or []
    text = {k: " ".join(json.dumps(o, ensure_ascii=False).lower()
                        for o in obs if entity_of(o) == k) for k in GOLD}
    allt = json.dumps(obs, ensure_ascii=False).lower()
    hit = {k: [g for g, ws in GOLD[k].items()
               if any(has(text[k], w) for w in ws)] for k in GOLD}
    return {"n_listed": len(obs), "hit": hit,
            "recall": {k: f"{len(hit[k])}/{len(GOLD[k])}" for k in GOLD},
            "total_hit": sum(len(v) for v in hit.values()),
            "stale": [s for s, ws in STALE.items()
                      if any(has(allt, w) for w in ws)],
            "replace": restate([s for s, ws in STALE.items()
                                if any(has(allt, w) for w in ws)]),
            "not_owed": [s for s, ws in NOT_OWED.items()
                         if any(has(allt, w) for w in ws)]}


def run(backend="xai"):
    from concurrent.futures import ThreadPoolExecutor
    jobs = [(n, s) for n in MODELS for s in range(SAMPLES)]

    def call(job):
        n, s = job
        model, extra = MODELS[n]
        return LLM(backend=backend, model=model, temperature=0.7,
                   max_tokens=9000, extra=extra).complete(
                       SYS, FACTS + "\n\n" + ASK, sample=s)

    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(call, jobs))
    rows, cost = [], 0.0
    for (n, s), r in zip(jobs, res):
        cost += r.cost_usd or 0.0
        a = parse(r.text)
        rows.append({"model": n, "sample": s, "parsed": a is not None,
                     **score(a), "tokens": [r.input_tokens, r.output_tokens,
                                            r.reasoning_tokens]})
    total = sum(len(v) for v in GOLD.values())
    out = {"gold_total": total, "rows": rows, "cost_usd": round(cost, 4)}
    for x in rows:
        print(x["model"], x["sample"], x["total_hit"], "/", total,
              x["recall"], x["stale"], x["not_owed"], x["n_listed"])
    (HERE / "obligations_results.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False))
    return out


if __name__ == "__main__":
    run()
