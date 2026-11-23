"""Experiment 1: the labour market around a tax practice (Chapter 62).

Reads BLS OEWS national estimates (May 2015, 2019, 2022, 2023, 2024;
extracted to sources/oews_national.csv from the BLS national files)
and the 2025-35 projections from the Occupational Outlook Handbook and
O*NET (2025 base year, read Nov 2026). OEWS counts wage and salary
jobs in May, so seasonal and self-employed preparers are missing; the
projections' 2025 base includes the self-employed, so the two sources
are not compared with each other.
Writes labour_results.json.
Run: python3 -m chapters.ch62_people.labour
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).parent
TITLES = {"00-0000": "All occupations", "13-2011": "Accountants",
          "13-2082": "Tax preparers", "43-3031": "Bookkeeping clerks"}
# Occupational Outlook Handbook and O*NET, 2025-35 projections
PROJ = {
    "13-2011": {"jobs_2025": 1595200, "change_pct": 5,
                "openings_per_year": 115300, "median_2025": 83680},
    "13-2082": {"jobs_2025": 95800, "change_pct": "5 to 6",
                "openings_per_year": 9400, "median_2025": 54920},
    "43-3031": {"jobs_2025": 1532400, "change_pct": -6,
                "openings_per_year": 144100, "median_2025": 50670},
}
PIPELINE = {  # AICPA 2026 Trends (4 Nov 2026); NASBA (18 Aug 2026)
    "bachelor_completions_2024_25_change_pct": 8.5,
    "cpa_exam_candidates_2025": 87660,
    "cpa_exam_new_candidates_2025": 36590,
    "cpa_exam_final_section_passers_2025": 23978,
}


def load():
    rows = list(csv.DictReader(open(HERE / "sources" /
                                    "oews_national.csv")))
    out = {}
    for r in rows:
        out.setdefault(r["occ_code"], {})[int(r["year"])] = {
            "emp": int(r["tot_emp"]), "median": int(r["a_median"])}
    return out


def main():
    d = load()
    res = {"oews": {}, "projections": PROJ, "pipeline": PIPELINE}
    allm = d["00-0000"]
    for occ, ys in d.items():
        first, last = min(ys), max(ys)
        emp_ix = ys[last]["emp"] / ys[first]["emp"]
        wage_ix = ys[last]["median"] / ys[first]["median"]
        rel = wage_ix / (allm[last]["median"] / allm[first]["median"])
        res["oews"][occ] = {
            "title": TITLES[occ],
            "emp": {y: v["emp"] for y, v in sorted(ys.items())},
            "median": {y: v["median"] for y, v in sorted(ys.items())},
            "emp_change_pct": round(100 * (emp_ix - 1), 1),
            "median_change_pct": round(100 * (wage_ix - 1), 1),
            "median_vs_all": round(rel, 3),
            "premium_over_all_last": round(
                ys[last]["median"] / allm[last]["median"], 2),
        }
        print(TITLES[occ], res["oews"][occ]["emp"],
              res["oews"][occ]["emp_change_pct"],
              res["oews"][occ]["median_change_pct"],
              res["oews"][occ]["median_vs_all"],
              res["oews"][occ]["premium_over_all_last"])
    tp = d["13-2082"]
    res["tax_prep_peak_to_2024_pct"] = round(
        100 * (tp[2024]["emp"] / max(v["emp"] for v in tp.values()) - 1),
        1)
    print("tax preparers 2024 vs peak", res["tax_prep_peak_to_2024_pct"])
    (HERE / "labour_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
