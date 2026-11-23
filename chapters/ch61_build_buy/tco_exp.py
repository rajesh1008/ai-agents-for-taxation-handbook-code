"""Experiment 3: three years of build, buy and configure (Chapter 61).

ILLUSTRATIVE. No vendor in this chapter publishes a per-return price,
so licence prices are assumptions and are swept across a range. The
measured inputs are the model cost per individual return ($0.0026,
Chapter 56, season_results.json) and Ashgrove's volume and loaded
rates as Chapter 56 set them (4,300 individual returns; preparer $62,
reviewer $118 an hour; themselves illustrative).
Writes tco_results.json.
Run: python3 -m chapters.ch61_build_buy.tco_exp
"""
import json
from pathlib import Path

from levy.procure.tco import Firm, Option, breakeven_returns, cost

HERE = Path(__file__).parent
# minutes saved per return: Chapter 56 (preparer 95 -> 38, reviewer
# 30 -> 24), the same for every option so that cost decides
PREP, REV = 57, 6
CH56 = HERE.parent / "ch56_economics" / "season_results.json"


def model_cost():
    d = json.loads(CH56.read_text())
    return d["individual_cost"]["model"]


def options(licence=25.0, platform=15.0, mc=None):
    mc = model_cost() if mc is None else mc
    return [
        Option("build", one_off=600_000, fixed_per_year=380_000,
               per_return=mc, eval_per_year=60_000,
               review_min_saved=REV, prep_min_saved=PREP,
               exit_cost=0),
        Option("buy", one_off=80_000, fixed_per_year=40_000,
               per_return=licence, eval_per_year=60_000,
               review_min_saved=REV, prep_min_saved=PREP,
               exit_cost=120_000),
        Option("configure", one_off=20_000, fixed_per_year=0,
               per_return=platform, eval_per_year=60_000,
               review_min_saved=REV, prep_min_saved=PREP,
               exit_cost=60_000),
        # configure the platform's agent, keep the firm's own control
        # layer: ledger, gold sets, review queue, evidence
        Option("hybrid", one_off=60_000, fixed_per_year=150_000,
               per_return=platform + mc, eval_per_year=60_000,
               review_min_saved=REV, prep_min_saved=PREP,
               exit_cost=20_000),
    ]


def main():
    mc = model_cost()
    firm = Firm(returns=[4300, 4500, 4700], preparer_rate=62.0,
                reviewer_rate=118.0, realised=0.5)
    res = {"model_cost_per_return": mc, "firm": firm.__dict__}
    res["base"] = {o.name: cost(o, firm) for o in options()}
    res["base_exit"] = {o.name: cost(o, firm, include_exit=True)["net"]
                        for o in options()}
    res["realised"] = {}
    for r in (0.25, 0.5, 1.0):
        f = Firm(firm.returns, 62.0, 118.0, r)
        res["realised"][r] = {o.name: round(cost(o, f)["net"])
                              for o in options()}
    res["breakeven"] = {o.name: breakeven_returns(o, firm)
                        for o in options()}
    # licence price at which buying costs as much as building
    sweep = []
    for lic in range(5, 65, 5):
        b = {o.name: cost(o, firm)["spend"] for o in options(licence=lic)}
        sweep.append({"licence": lic, "buy": round(b["buy"]),
                      "build": round(b["build"])})
    res["sweep"] = sweep
    lo, hi = 0.0, 500.0
    for _ in range(60):
        mid = (lo + hi) / 2
        b = {o.name: cost(o, firm)["spend"] for o in options(licence=mid)}
        lo, hi = (mid, hi) if b["buy"] < b["build"] else (lo, mid)
    res["licence_parity"] = round(lo, 2)
    # volume at which building costs the same as buying at $25
    def gap(n):
        f = Firm([n] * 3, 62.0, 118.0, 0.5)
        b = {o.name: cost(o, f)["spend"] for o in options()}
        return b["build"] - b["buy"]
    n = 1000
    while gap(n) > 0 and n < 1_000_000:
        n += 100
    res["volume_parity_at_25"] = n
    # model price shock: ten times the measured per-return cost
    res["model_x10"] = round(cost(options(mc=mc * 10)[0], firm)["spend"]
                             - cost(options()[0], firm)["spend"])
    # evaluation as a share of each option's spend
    res["eval_share"] = {k: round(180_000 / v["spend"], 3)
                         for k, v in res["base"].items()}
    # what the hybrid's own control layer must save to pay for itself:
    # Chapter 56's expected escaped-error cost per return at review
    # catch rates 0.5 and 0.9 (point, low, high)
    er = json.loads(CH56.read_text())["error_risk"]["expected_cost"]
    extra = (res["base"]["hybrid"]["spend"]
             - res["base"]["configure"]["spend"]) / sum(firm.returns)
    res["hybrid_extra_per_return"] = round(extra, 2)
    res["catch_gain"] = {k: round(er["0.5"][k] - er["0.9"][k], 2)
                         for k in ("point", "low", "high")}
    (HERE / "tco_results.json").write_text(json.dumps(res, indent=1))
    print("model per return", mc)
    for k, v in res["base"].items():
        print(k, round(v["spend"]), round(v["saved"]), round(v["net"]),
              [round(y["net"]) for y in v["years"]])
    print("with exit", {k: round(v) for k, v in res["base_exit"].items()})
    print("realised", res["realised"])
    print("breakeven", res["breakeven"])
    print("parity licence", res["licence_parity"], "volume",
          res["volume_parity_at_25"], "model x10", res["model_x10"])
    print("eval share", res["eval_share"])
    print("sweep", sweep)
    print("hybrid extra/return", res["hybrid_extra_per_return"],
          "catch 0.5->0.9 saves", res["catch_gain"])


if __name__ == "__main__":
    main()
