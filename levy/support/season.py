"""Seasonal hiring with a learning curve, as an integer programme.

A class that starts in week s is paid from week s to the end of
the season and contributes CURVE[w - s] of an experienced agent in
week w, times survival. Weeks before the season are negative."""
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

# Weeks since start: 3 classroom, 2 nesting at 50%, 4 at 80%, then 1.
CURVE = [0.0, 0.0, 0.0, 0.5, 0.5, 0.8, 0.8, 0.8, 0.8]


def productivity(k, curve=CURVE):
    if k < 0:
        return 0.0
    return curve[k] if k < len(curve) else 1.0


def hiring_plan(need, start_staff, first_week=-10, new_keep=0.97,
                old_keep=0.99, class_max=25, curve=CURVE):
    """Hires per start week meeting need[w] (experienced-agent
    equivalents, w = 0 .. len(need)-1) at least paid cost."""
    weeks = range(len(need))
    starts = list(range(first_week, len(need)))
    m = len(starts)
    a = np.zeros((len(need), m))
    for w in weeks:
        for j, s in enumerate(starts):
            k = w - s
            if k >= 0:
                a[w, j] = productivity(k, curve) * new_keep ** k
    old = np.array([start_staff * old_keep ** (w - first_week)
                    for w in weeks])
    lb = np.array(need, float) - old
    cost = np.array([sum(new_keep ** (w - s)
                         for w in range(s, len(need))) for s in starts])
    res = milp(cost, constraints=[LinearConstraint(a, lb=lb)],
               integrality=np.ones(m), bounds=Bounds(0, class_max))
    if not res.success:
        raise RuntimeError(res.message)
    x = np.round(res.x).astype(int)
    eff = old + a @ x
    heads = [round(start_staff * old_keep ** (w - first_week)
                   + sum(x[j] * new_keep ** (w - s)
                         for j, s in enumerate(starts) if s <= w))
             for w in weeks]
    return {"hires": {s: int(n) for s, n in zip(starts, x) if n},
            "total_hires": int(x.sum()),
            "paid_new_weeks": round(float(cost @ x), 1),
            "need": list(need),
            "effective": [round(float(e), 1) for e in eff],
            "heads": heads}
