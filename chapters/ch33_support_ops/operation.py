"""Kestrel Software's support operation (synthetic; every volume,
time and percentage here is an illustrative assumption, labelled
as such in the chapter). Run from code/:

    python -m chapters.ch33_support_ops.operation
"""
from levy.support import erlang, roster

# Voice, the peak Monday of the season, 08:00 to 22:00 Eastern,
# 28 half-hours. Shape weights sum to 100.
SHAPE = [2.0, 3.0, 4.0, 4.6, 5.0, 5.1, 5.0, 4.8, 4.5, 4.4, 4.6,
         4.8, 4.7, 4.5, 4.3, 4.1, 3.9, 3.7, 3.5, 3.4, 3.4, 3.5,
         3.6, 3.4, 3.0, 2.5, 1.9, 1.3]
PEAK_DAY_CALLS = 6000
AHT = 840            # seconds, voice, experienced expert
TARGET, WITHIN = 0.80, 60
MAX_OCC = 0.90       # Kestrel's cap on planned occupancy

# Shrinkage, share of paid time not available for contacts.
SHRINKAGE = {"paid breaks": 0.06, "coaching and meetings": 0.05,
             "training": 0.04, "absence": 0.07,
             "offline work": 0.04}


def labels():
    out = []
    for i in range(len(SHAPE)):
        h, m = divmod(8 * 60 + 30 * i, 60)
        out.append(f"{h:02d}:{m:02d}")
    return out


def volumes(total=PEAK_DAY_CALLS):
    s = sum(SHAPE)
    v = [round(total * w / s) for w in SHAPE]
    return v


def shrinkage():
    return round(sum(SHRINKAGE.values()), 4)


def day_plan(total=PEAK_DAY_CALLS, aht=AHT, max_occ=MAX_OCC,
             max_part_share=0.3):
    vols = volumes(total)
    req = roster.requirement(vols, aht, TARGET, WITHIN,
                             shrinkage(), max_occ)
    heads = [h for _, h in req]
    menu = roster.shift_menu(len(vols))
    plan = roster.roster(heads, menu, max_part_share)
    cov = roster.coverage(plan, menu, len(vols))
    return {"volumes": vols, "req": req, "heads": heads,
            "plan": plan, "coverage": cov,
            "paid_hours": roster.paid_hours(plan, menu),
            "required_hours": sum(heads) / 2}


if __name__ == "__main__":
    d = day_plan()
    print("shrinkage", shrinkage(), "calls", sum(d["volumes"]))
    for lab, v, (n, h), c in zip(labels(), d["volumes"], d["req"],
                                 d["coverage"]):
        print(lab, v, n, h, c, round(erlang.occupancy(v, AHT, n), 3))
    print(d["plan"])
    print("paid", d["paid_hours"], "required", d["required_hours"])
