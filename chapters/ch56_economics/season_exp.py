"""Experiment 3: cost per outcome for the 2028 season (Chapter 56).

Model cost per unit comes from measurements: per document, note, review
and letter from Experiment 2 (stage_results.json); per reconciliation
and per memo draft from the cache meter (meter_results.json, upper
bounds). Volumes are the 2028 season's client counts used since
Chapter 51. Documents per return, staff minutes and loaded hourly costs
are Ashgrove's planning figures (ASSUMPTIONS, illustrative), and the
chapter says so wherever they appear.
No model calls. Writes season_results.json.
Run: python3 -m chapters.ch56_economics.season_exp
"""
import json
from pathlib import Path

from levy.economics.prices import BATCH_DISCOUNT
from levy.evals.stats import wilson

HERE = Path(__file__).parent
G420 = "grok-4.20-0309-non-reasoning"

VOLUMES = {"individual": 4300, "business": 650}
ASSUMPTIONS = {
    "docs_per_1040": 11, "recs_per_business": 12, "docs_per_business": 30,
    "memo_share_business": 0.2, "memo_drafts": 2,
    "rate": {"preparer": 62.0, "reviewer": 118.0, "admin": 41.0},
    # minutes per individual return, 2027 season vs 2028 with agents
    "minutes_before": {"preparer": 95, "reviewer": 30, "admin": 15},
    "minutes_after": {"preparer": 38, "reviewer": 24, "admin": 9},
    # extra minutes the agents' own errors cost a person
    "min_per_false_alarm": 3.0, "min_per_letter_fix": 1.5,
    "min_per_person_doc": 6.0,
    # silent-error analysis: share of messy documents in a return (the
    # synthetic mix of Experiment 2), reviewer catch rates to compare,
    # and the firm's unbilled cost of correcting an error after filing
    "messy_share": 0.3, "catch_rates": [0.5, 0.9],
    "cost_per_escaped_error": 350.0,
}


def per_unit():
    s = json.loads((HERE / "stage_results.json").read_text())
    m = json.loads((HERE / "meter_results.json").read_text())
    n_h = len(s["flags"])
    doc_model = s[G420]["usd"] / s["docs"]
    doc_casc = s["cascade"]["usd"] / s["docs"]
    rec_key = [k for k in m if k.startswith("reconciliation")][0]
    memo_key = [k for k in m if k.startswith("research memo")][0]
    return {
        "doc_model": doc_model, "doc_cascade": doc_casc,
        "doc_g43": s["grok-4.3"]["usd"] / s["docs"],
        "note": s["stages"]["note"]["usd"] / n_h,
        "review": s["stages"]["review"]["usd"] / n_h,
        "letter": s["stages"]["letter"]["usd"] / n_h,
        # one brief over nine exceptions = one month's reconciliation
        "reconciliation": m[rec_key]["usd_upper"] / 4,
        "memo_draft": m[memo_key]["usd_upper"] / m[memo_key]["calls"],
        "false_alarm_rate": s["audit"]["review_false_alarms"] / n_h,
        "letter_fix_rate": 1 - s["audit"]["letter_years"].get("2025", 0)
        / n_h,
        "person_doc_rate": s["cascade"]["person"] / s["docs"],
    }


def individual(u, a, design):
    d = a["docs_per_1040"]
    doc = {"model": u["doc_model"], "cascade": u["doc_cascade"],
           "g43": u["doc_g43"]}[design]
    stages = {"extraction": d * doc, "note": u["note"],
              "review": u["review"], "letter": u["letter"]}
    return stages


def human(u, a, minutes):
    r = a["rate"]
    base = sum(minutes[k] / 60 * r[k] for k in minutes)
    hidden = (u["false_alarm_rate"] * a["min_per_false_alarm"] / 60
              * r["reviewer"]
              + u["letter_fix_rate"] * a["min_per_letter_fix"] / 60
              * r["admin"]
              + u["person_doc_rate"] * a["docs_per_1040"]
              * a["min_per_person_doc"] / 60 * r["preparer"])
    return base, hidden


def error_risk(a):
    """Silent extraction errors per return, from Experiment 2's counts:
    1 silent error in the 14 messy documents the model accepted, none in
    the 56 clean documents the parser accepted."""
    s = json.loads((HERE / "stage_results.json").read_text())
    k, n = s["cascade"]["silent_wrong"], s["cascade"]["model"]
    lo, hi = wilson(k, n)
    messy_docs = a["docs_per_1040"] * a["messy_share"]
    out = {"silent": k, "accepted_by_model": n, "rate": k / n,
           "rate_ci": [lo, hi], "messy_docs_per_return": messy_docs}
    for name, p in (("point", k / n), ("low", lo), ("high", hi)):
        out["p_return_" + name] = 1 - (1 - p) ** messy_docs
    out["expected_cost"] = {
        str(c): {nm: out["p_return_" + nm] * (1 - c)
                 * a["cost_per_escaped_error"]
                 for nm in ("point", "low", "high")}
        for c in a["catch_rates"]}
    return out


def main():
    a, u = ASSUMPTIONS, per_unit()
    out = {"per_unit": u, "assumptions": a, "volumes": VOLUMES}
    designs = {}
    for design in ("model", "cascade", "g43"):
        st = individual(u, a, design)
        designs[design] = {"stages": st, "per_return": sum(st.values())}
    out["individual_model"] = designs
    st = designs["cascade"]["stages"]
    batch = sum(st.values()) - BATCH_DISCOUNT * (st["note"] + st["letter"])
    out["batch_per_return"] = batch
    hb, _ = human(u, a, a["minutes_before"])
    ha, hidden = human(u, a, a["minutes_after"])
    model = designs["cascade"]["per_return"]
    out["individual_cost"] = {
        "before_human": hb, "after_human": ha, "hidden_human": hidden,
        "model": model, "after_total": ha + hidden + model,
        "model_share": model / (ha + hidden + model)}
    bus = (a["recs_per_business"] * u["reconciliation"]
           + a["docs_per_business"] * u["doc_cascade"]
           + u["note"] + u["review"] + u["letter"]
           + a["memo_share_business"] * a["memo_drafts"] * u["memo_draft"])
    out["business_model_per_client"] = bus
    season = (VOLUMES["individual"] * model + VOLUMES["business"] * bus)
    season_g43 = (VOLUMES["individual"] * designs["g43"]["per_return"]
                  + VOLUMES["business"] * bus)
    out["season_model_usd"] = season
    out["season_model_usd_g43_extraction"] = season_g43
    out["season_human_saving"] = VOLUMES["individual"] * (hb - ha - hidden)
    out["season_hidden_human"] = VOLUMES["individual"] * hidden
    out["error_risk"] = error_risk(a)
    (HERE / "season_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items()
                      if k not in ("assumptions",)}, indent=1))


if __name__ == "__main__":
    main()
