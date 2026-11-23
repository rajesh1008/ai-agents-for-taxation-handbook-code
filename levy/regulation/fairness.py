"""Selection disparity and reason codes for a risk-scoring model.

select(): the top `rate` share of a population by score.
rate_ratio(): audit (selection) rate of group 1 over group 0, where
the group label is held out of the model and used only to measure.
yield_stats(): what the selection finds, by the measure chosen.
reasons(): the largest contributions of a linear model to one score,
in plain words, the kind of answer Art 86 of the EU AI Act and the
Colorado 30-day notice ask for.
counterfactual(): the smallest single-feature change that takes one
selected person below the cut-off, or None.
"""
import numpy as np


def select(score, rate):
    n = len(score)
    k = max(1, int(round(rate * n)))
    idx = np.argsort(-score, kind="stable")[:k]
    sel = np.zeros(n, dtype=bool)
    sel[idx] = True
    cut = score[idx[-1]]
    return sel, float(cut)


def rate_ratio(sel, group):
    g1 = sel[group == 1].mean()
    g0 = sel[group == 0].mean()
    return float(g1 / g0) if g0 > 0 else float("inf"), float(g1), \
        float(g0)


def yield_stats(sel, any_adj, dollars):
    return {"selected": int(sel.sum()),
            "no_change_rate": float(1 - any_adj[sel].mean()),
            "dollars_found": float(dollars[sel].sum()),
            "dollars_per_audit": float(dollars[sel].mean())}


def reasons(coef, x, names, mean, top=3):
    contrib = coef * (x - mean)
    order = np.argsort(-contrib)
    out = []
    for i in order[:top]:
        if contrib[i] <= 0:
            break
        out.append((names[i], float(contrib[i])))
    return out


def counterfactual(coef, intercept, x, cut, names, bounds):
    """Single-feature moves within bounds that bring the score under
    the cut-off; returns the one with the smallest relative change."""
    s = float(intercept + coef @ x)
    best = None
    for i, n in enumerate(names):
        if coef[i] == 0:
            continue
        need = (cut - s) / coef[i]
        lo, hi = bounds[n]
        nv = x[i] + need - np.sign(coef[i]) * 1e-6
        if not (lo <= nv <= hi):
            continue
        rel = abs(need) / (hi - lo)
        if best is None or rel < best[2]:
            best = (n, float(nv), float(rel))
    return best
