"""Experiment 2 (Chapter 53): one incident, every clock.

Scenario A: a Pune viewer credential is used from an unknown host and
the day's queue is exposed: 214 clients' page images, Northbridge
India's payroll batch (412), the five Northbridge GmbH secondees and
the Pune staff directory (18). Scenario B: the whole Pune viewer
cache, every client routed through Pune this season. Awareness is
taken as 10:40 IST on Thursday 2 March 2028 for every regime; the
incident record must justify that instant regime by regime.
Run: python3 -m chapters.ch53_privacy.breach_exp
"""
import json
from datetime import datetime
from pathlib import Path

from chapters.ch53_privacy.population import flows
from levy.privacy.breach import clocks
from levy.privacy.regimes import Flow

HERE = Path(__file__).parent
AWARE = datetime(2028, 3, 2, 10, 40)
DAY = {"US-IN": 180, "US-OH": 10, "US-IL": 9, "US-MI": 6, "US-CA": 4,
       "DE": 2, "GB": 1, "US-FL": 2}


def scenario_a():
    a = {Flow("client", r, "ashgrove", "US", "IN", "return"): n
         for r, n in DAY.items()}
    a[Flow("client_employee", "IN", "northbridge_india", "IN", "IN",
           "payroll")] = 412
    a[Flow("client_employee", "DE", "northbridge_gmbh", "DE", "IN",
           "payroll")] = 5
    a[Flow("staff", "IN", "ashgrove", "US", "IN", "contact")] = 18
    return a


def scenario_b():
    return {f: n for f, n in flows().items()
            if f.processed_in == "IN" and f.subject == "client"}


def show(name, cs):
    rows = []
    for c in cs:
        due = c.due.strftime("%a %d %b %H:%M") if c.due else "no fixed"
        hrs = (round((c.due - AWARE).total_seconds() / 3600, 1)
               if c.due else None)
        rows.append({"regime": c.regime, "recipient": c.recipient,
                     "due": due, "hours": hrs, "subjects": c.subjects,
                     "note": c.note})
        print(f"{name} {due:>18} {str(hrs):>6} {c.regime:15} "
              f"{c.recipient:26} {c.subjects}")
    return rows


def main():
    out = {}
    for name, sc in (("A", scenario_a()), ("B", scenario_b())):
        out[name] = {"subjects": sum(sc.values()),
                     "clocks": show(name, clocks(sc, AWARE))}
        print(name, "subjects", out[name]["subjects"])
    (HERE / "breach_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
