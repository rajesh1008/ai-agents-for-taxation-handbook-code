"""Experiment 1 (Chapter 54): the inventory under the EU AI Act and
two US state laws, on the story date (24 April 2028), with the
Colorado result under both readings of "financial service".
Run: python3 -m chapters.ch54_ai_regulation.aiact_exp
"""
import json
from datetime import date
from pathlib import Path

from chapters.ch54_ai_regulation.inventory import SYSTEMS, USES
from levy.regulation.aiact import classify, high_risk, summary
from levy.regulation.statelaw import duties

HERE = Path(__file__).parent
DAY = date(2028, 4, 24)


def main():
    rows, results = [], []
    for s in SYSTEMS:
        r = classify(s)
        results.append(r)
        hr, why = high_risk(s)
        u = USES[s.key]
        rows.append({
            "key": s.key, "name": s.name, "eu_in_scope": r.in_scope,
            "eu_tier": r.tier, "annex_iii_reading": why,
            "eu_provisions": [o.provision for o in r.due_by(DAY)],
            "note": r.note,
            "co_narrow": [d.section for d in duties(u, DAY, False)
                          if d.law.startswith("Colorado")],
            "co_broad": [d.section for d in duties(u, DAY, True)
                         if d.law.startswith("Colorado")],
            "utah": [d.section for d in duties(u, DAY)
                     if d.law.startswith("Utah")],
            "utah_2027_06": [d.section for d in
                             duties(u, date(2027, 6, 30))
                             if d.law.startswith("Utah")],
        })
    out = {"day": DAY.isoformat(), "tiers": summary(results),
           "annex_iii_listed": sum(1 for s in SYSTEMS if s.annex_iii),
           "annex_iii_high_if_in_scope": sum(
               1 for s in SYSTEMS if high_risk(s)[0]),
           "co_narrow_systems": [r["key"] for r in rows
                                 if r["co_narrow"]],
           "co_broad_systems": [r["key"] for r in rows
                                if r["co_broad"]],
           "rows": rows}
    (HERE / "aiact_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "rows"},
                     indent=1))
    for r in rows:
        print(r["key"], r["eu_tier"], r["eu_provisions"],
              "CO", r["co_narrow"] and "Y", r["co_broad"] and "Y",
              "UT", r["utah"], r["utah_2027_06"])


if __name__ == "__main__":
    main()
