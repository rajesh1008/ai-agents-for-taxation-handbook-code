"""Experiment 3 (Chapter 53): erasure requests against retention.

Twelve synthetic requests received in March 2028 from former clients:
four US residents, five US citizens resident in the EU, two in the UK
and one in India. Each holds records in the document store and client
file (US retention to the later of the assessment period and 6107(b))
and, for 2027 clients, in the derived stores. decide() returns what
to erase and on what ground; the experiment counts both and records
which ground the GDPR cases rest on.
Run: python3 -m chapters.ch53_privacy.erasure_exp
"""
import json
from collections import Counter
from datetime import date
from pathlib import Path

from levy.privacy.erasure import Holding, decide, summary

HERE = Path(__file__).parent
TODAY = date(2028, 3, 20)
REQ = [("R01", "US-IN", 2027), ("R02", "US-OH", 2024),
       ("R03", "US-IN", 2023), ("R04", "US-CA", 2027),
       ("R05", "DE", 2027), ("R06", "DE", 2025), ("R07", "FR", 2022),
       ("R08", "NL", 2027), ("R09", "IE", 2026), ("R10", "GB", 2027),
       ("R11", "GB", 2024), ("R12", "IN", 2027)]
GDPR = {"DE", "FR", "NL", "IE", "GB"}


def holdings(last_year):
    hs = [Holding("documents", date(last_year + 3, 4, 15),
                  "assessment period"),
          Holding("client_file", date(last_year + 3, 6, 30),
                  "6107(b)")]
    if last_year >= 2027:
        for s in ("model_cache", "vector_index", "shadow_log"):
            hs.append(Holding(s, date(last_year + 3, 4, 15), ""))
    return hs


def main():
    rows, grounds = [], Counter()
    tot = Counter()
    for rid, res, yr in REQ:
        law = ("domestic law" if res == "GB"
               else "Union or Member State law")
        ds = decide(holdings(yr), res in GDPR, TODAY, law)
        for d in ds:
            grounds[d.ground.split(" to ")[0][:40]] += 1
        s = summary(ds)
        tot.update(s)
        rows.append({"id": rid, "residence": res, "last_year": yr,
                     "summary": s,
                     "decisions": [[d.store, d.action, d.ground]
                                   for d in ds]})
        print(rid, res, yr, s)
    out = {"requests": len(REQ), "totals": dict(tot),
           "grounds": dict(grounds), "rows": rows}
    print(dict(tot)); print(dict(grounds))
    (HERE / "erasure_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
