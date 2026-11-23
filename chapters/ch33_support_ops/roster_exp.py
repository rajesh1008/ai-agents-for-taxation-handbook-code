"""Experiment 2 (no model call): the peak Monday's roster under
three shift menus, and the season's hiring plan with nesting.

    python -m chapters.ch33_support_ops.roster_exp
"""
import json
from pathlib import Path

from levy.support import roster
from levy.support.season import hiring_plan

from .operation import AHT, MAX_OCC, TARGET, WITHIN, shrinkage, volumes

HERE = Path(__file__).resolve().parent

MENUS = {
    "full-time, fixed break": dict(part_time=False),
    "full-time, break in hour 4 or 5": dict(
        part_time=False, break_offsets=(6, 7, 8, 9, 10)),
    "plus part-time (up to 30%)": dict(
        break_offsets=(6, 7, 8, 9, 10)),
}

# Weekly voice volume as a share of the peak week (illustrative),
# weeks 1 to 16 of the season, January to the April deadline week.
WEEKS = [0.30, 0.45, 0.55, 0.70, 0.80, 0.75, 0.62, 0.55, 0.50,
         0.48, 0.50, 0.55, 0.65, 0.80, 0.95, 1.00]


def day_rosters():
    vols = volumes()
    req = roster.requirement(vols, AHT, TARGET, WITHIN, shrinkage(),
                             MAX_OCC)
    heads = [h for _, h in req]
    out = []
    for name, kw in MENUS.items():
        menu = roster.shift_menu(len(vols), **kw)
        share = 0.3 if kw.get("part_time", True) else None
        plan = roster.roster(heads, menu, share)
        paid = roster.paid_hours(plan, menu)
        out.append({"menu": name, "people": sum(plan.values()),
                    "paid_hours": paid,
                    "over": round(paid / (sum(heads) / 2) - 1, 3)})
    return {"required_hours": sum(heads) / 2,
            "peak_heads": max(heads), "rosters": out}


def season(people):
    """need[w]: people on the roster for week w's busiest day, if
    everyone works it (days off are Exercise 5)."""
    need = [round(people * w) for w in WEEKS]
    out = {}
    for name, curve in CURVES.items():
        out[name] = hiring_plan(need, start_staff=100, class_max=40,
                                curve=curve)
    return out


# The learning curve as planned, none at all, and a what-if in
# which assisted nesting reaches 80% sooner (an assumption to test,
# not a measured result).
CURVES = {
    "planned": [0.0, 0.0, 0.0, 0.5, 0.5, 0.8, 0.8, 0.8, 0.8],
    "no learning curve": [],
    "what-if: assisted nesting": [0.0, 0.0, 0.0, 0.6, 0.8, 0.9, 0.9],
}


def run():
    d = day_rosters()
    res = {"day": d, "season": season(d["rosters"][-1]["people"])}
    (HERE / "roster_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    r = run()
    print(json.dumps(r, indent=1))
