"""Experiment 1b: is the deadline peak stable? (Chapter 59).

For each season in the IRS weekly file, tax-professional e-file
receipts in seven-day steps only (gaps in a year's reporting are
skipped, never spread), from the season's start to the second week of
May. Reports the largest week, its date, its multiple of the median
seven-day week ending before 15 April (as Experiment 1), and the share of the year's receipts that arrived after
the last May figure. 2020 and 2021 are reported but flagged: the
deadline moved to 15 July 2020 and 17 May 2021.
Writes season_history.json.
Run: python3 -m chapters.ch59_seasonality.season_history
"""
import json
import statistics as st
from pathlib import Path

from chapters.ch59_seasonality.season_curve import load

HERE = Path(__file__).parent
MOVED = {2020: "deadline 15 July", 2021: "deadline 17 May"}


def main():
    out = {}
    for y, s in sorted(load().items()):
        weeks = []
        for a, b in zip(s, s[1:]):
            if (b["date"] - a["date"]).days == 7 and b["date"].month <= 5:
                weeks.append((b["date"], b["taxpro"] - a["taxpro"]))
        if len(weeks) < 8:
            out[y] = {"note": f"only {len(weeks)} seven-day weeks"}
            continue
        top = max(weeks, key=lambda w: w[1])
        before = [w for d, w in weeks if (d.month, d.day) < (4, 15)]
        med = st.median(before)
        may = [p for p in s if p["date"].month <= 5][-1]
        last = s[-1]
        rec = {"weeks": len(weeks), "peak_week": top[0].isoformat(),
               "peak": top[1], "multiple": round(top[1] / med, 2)}
        if last["date"].month == 12:
            rec["after_may_share"] = round(
                1 - may["taxpro"] / last["taxpro"], 4)
        if y in MOVED:
            rec["note"] = MOVED[y]
        out[y] = rec
    (HERE / "season_history.json").write_text(json.dumps(out, indent=1))
    for y, r in out.items():
        print(y, r)


if __name__ == "__main__":
    main()
