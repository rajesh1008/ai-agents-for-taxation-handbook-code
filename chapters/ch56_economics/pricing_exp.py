"""Experiment 5: three ways to price a standard individual return after
the agents (Chapter 56).

Costs per return come from season_results.json (staff minutes and
rates are Ashgrove's planning figures, illustrative). Fee, billing
rate and overhead per return are also Ashgrove's illustrative figures.
Policies:
  hourly       fee = staff hours x blended billing rate, so every saved
               minute leaves the fee
  fixed, kept  the 2027 fixed fee is kept; the client sees no change
  fixed, share the fixed fee falls by a disclosed share of the saving
No model calls. Writes pricing_results.json.
Run: python3 -m chapters.ch56_economics.pricing_exp
"""
import json
from pathlib import Path

from levy.economics.pricing import share_savings, unit_economics

HERE = Path(__file__).parent
FEE_2027, BILL_RATE, OVERHEAD = 640.0, 240.0, 210.0


def main():
    s = json.loads((HERE / "season_results.json").read_text())
    a, c = s["assumptions"], s["individual_cost"]
    h_before = sum(a["minutes_before"].values()) / 60
    h_after = sum(a["minutes_after"].values()) / 60
    cost_before = c["before_human"] + OVERHEAD
    cost_after = c["after_total"] + OVERHEAD
    rows = {
        "2027 fixed fee": unit_economics(FEE_2027, 0, 0, 0, cost_before),
        "hourly, 2027 hours": unit_economics(h_before * BILL_RATE, 0, 0, 0,
                                             cost_before),
        "hourly, 2028 hours": unit_economics(h_after * BILL_RATE, 0, 0, 0,
                                             cost_after),
        "fixed fee kept": unit_economics(FEE_2027, 0, 0, 0, cost_after),
    }
    for share in (0.25, 0.5):
        fee = share_savings(FEE_2027, cost_before, cost_after, share)
        rows[f"fixed, {int(share * 100)}% of saving shared"] = (
            unit_economics(fee, 0, 0, 0, cost_after))
    out = {"hours_before": h_before, "hours_after": h_after,
           "cost_before": cost_before, "cost_after": cost_after,
           "rows": rows, "volume": s["volumes"]["individual"]}
    out["season_margin"] = {k: v["margin"] * out["volume"]
                            for k, v in rows.items()}
    (HERE / "pricing_results.json").write_text(json.dumps(out, indent=1))
    for k, v in rows.items():
        print(f"{k:34s} fee {v['fee']:7.2f} cost {v['cost']:7.2f} "
              f"margin {v['margin']:7.2f} ({100 * v['margin_pct']:.0f}%)")
    print(round(h_before, 2), round(h_after, 2))


if __name__ == "__main__":
    main()
