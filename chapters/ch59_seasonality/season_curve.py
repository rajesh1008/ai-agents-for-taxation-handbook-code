"""Experiment 1: the season curve from the IRS's own statistics
(Chapter 59).

The IRS publishes cumulative weekly filing-season statistics (file
saved in sources/). For the 2025 and 2026 seasons this script takes
e-filed returns received from tax professionals, turns the cumulative
Friday figures into weekly receipts, and reports each week's share of
the professional returns received by early May, the deadline week's
multiple of the median week, and the share of the year's professional
returns received after early May (mostly extensions, to mid-October).
It then spreads Ashgrove's 4,300 individual returns by the 2026 curve,
compares that with Chapter 58's planning profile, and re-runs Chapter
58's queue model on the real curve.
The IRS counts returns when received, which for a firm is after review;
the curve is a proxy for review load a few days earlier, and the
chapter says so.
No model calls. Writes season_results.json.
Run: python3 -m chapters.ch59_seasonality.season_curve
"""
import csv
import json
from datetime import date
from pathlib import Path
from statistics import median

from chapters.ch58_human_review import queue_exp as Q

HERE = Path(__file__).parent
SRC = HERE / "sources" / "irs_filing_season_statistics.csv"


def load():
    rows = {}
    with open(SRC, encoding="latin-1") as f:
        for r in csv.reader(f):
            if not r or not r[0].strip().isdigit():
                continue
            y, m, d = int(r[0]), int(r[1]), int(r[2])
            num = lambda s: int(s.replace(",", "").strip() or 0)
            rows.setdefault(y, []).append(
                {"date": date(y, m, d), "total": num(r[3]),
                 "taxpro": num(r[6])})
    for y in rows:
        rows[y].sort(key=lambda x: x["date"])
    return rows


def weekly(season, start, until):
    """Weekly tax-pro receipts between consecutive Fridays up to
    'until'; the first figure covers the season's opening days."""
    pts = [p for p in season if p["date"] <= until]
    out, prev = [], 0
    for p in pts:
        out.append({"week_ending": p["date"].isoformat(),
                    "taxpro": p["taxpro"] - prev})
        prev = p["taxpro"]
    return out


def main():
    data = load()
    out = {}
    for y, start in ((2025, date(2025, 1, 27)), (2026, date(2026, 1, 26))):
        s = data[y]
        may = [p for p in s if p["date"].month == 5][-1]["date"]
        wk = weekly(s, start, may)
        spring = sum(w["taxpro"] for w in wk)
        year_end = max(p["taxpro"] for p in s)
        dl = [w for w in wk if date.fromisoformat(w["week_ending"])
              >= date(y, 4, 15)][0]
        regular = [w["taxpro"] for w in wk[1:]
                   if date.fromisoformat(w["week_ending"]) < date(y, 4, 15)]
        out[y] = {"weeks": wk, "spring_total": spring,
                  "latest_total": year_end,
                  "after_spring_share": round(1 - spring / year_end, 4),
                  "deadline_week": dl,
                  "deadline_multiple_of_median":
                      round(dl["taxpro"] / median(regular), 2),
                  "deadline_week_share": round(dl["taxpro"] / spring, 4)}
    # Ashgrove's 12 review weeks on the 2026 curve: weeks ending 6 Feb
    # (two opening weeks, split evenly) to 17 April
    w26 = [w["taxpro"] for w in out[2026]["weeks"]]
    first = w26[0] / 2
    span = [first, first] + w26[1:11]
    share = [round(x / sum(span), 4) for x in span]
    out["ashgrove_profile_2026"] = share
    out["ch58_profile"] = Q.PLAN["week_share"]
    # re-run Chapter 58's queue on the real curve
    saved = list(Q.PLAN["week_share"])
    Q.PLAN["week_share"] = share
    items, ext = Q.arrivals()
    res = {"returns": len(items), "review_hours_by_week":
           Q.peak_week(items), "staffing": {}}
    for c in (4, 5, 6):
        res["staffing"][c] = {"risk_first": Q.simulate(items, c, "risk"),
                              "pressure": Q.pressure(items, c)}
    Q.PLAN["week_share"] = saved
    out["queue_on_real_curve"] = res
    (HERE / "season_results.json").write_text(json.dumps(out, indent=1))
    for y in (2025, 2026):
        o = out[y]
        print(y, o["spring_total"], o["latest_total"],
              o["after_spring_share"], o["deadline_week"],
              o["deadline_multiple_of_median"], o["deadline_week_share"])
        print([w["taxpro"] for w in o["weeks"]])
    print("profile", share)
    print("ch58", Q.PLAN["week_share"])
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
