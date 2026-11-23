"""Experiment 2 (Chapter 54): a race-blind selection model and the
objective it is trained on.

A synthetic population of 200,000 returns, made here and nowhere
else; the parameters below are illustrative choices, written down
before the run (run 2; run 1 is kept in fairness_run1_results.json:
its income term made the average EITC adjustment larger than the
rest, against the premise, and was corrected), and are not estimates of any real population. The
group label (1 for 15 per cent of people) is never a model input; it
is used only to measure selection rates. EITC claims are more common
in group 1, as the Stanford study found for Black taxpayers, and EITC
errors are frequent but small; Schedule C and high-income errors are
rarer and larger.

A random "research" sample of 5,000 audits (in the spirit of the
IRS National Research Program) trains two models on the same
features:
  A: logistic regression for P(any adjustment) (no-change rate);
  B: linear regression for expected dollars of adjustment;
  C: gradient-boosted trees for expected dollars (added after B found
     fewer dollars than A, to ask whether that was the objective or
     the model class).
Each model selects the top 0.5 per cent of the population. We report
the group selection-rate ratio, the no-change rate, and the dollars
found. The question is whether the mechanism the study describes,
an objective that favours certain-but-small adjustments, produces a
disparity from a race-blind model in this toy world; the size of any
ratio here says nothing about the IRS.
Run: python3 -m chapters.ch54_ai_regulation.fairness_exp
"""
import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression

from levy.regulation.fairness import (counterfactual, rate_ratio,
                                      reasons, select, yield_stats)

HERE = Path(__file__).parent
N, NRP, RATE, SEED = 200_000, 5_000, 0.005, 54
NAMES = ["eitc", "schc", "log_income", "refund_k", "ded_ratio"]


def population(seed=SEED):
    rng = np.random.default_rng(seed)
    g = (rng.random(N) < 0.15).astype(int)
    eitc = (rng.random(N) < np.where(g == 1, 0.35, 0.12)).astype(int)
    schc = (rng.random(N) < 0.12).astype(int)
    mu = np.where(g == 1, 10.6, 11.0) - 0.5 * eitc
    log_inc = rng.normal(mu, 0.8)
    refund = np.clip(rng.normal(1.5 + 3.0 * eitc, 1.2), 0, None)
    ded = np.clip(rng.beta(2, 12, N) + 0.05 * schc, 0, 1)
    p_adj = 1 / (1 + np.exp(-(-2.6 + 1.6 * eitc + 0.9 * schc
                              + 3.0 * (ded - 0.15))))
    adj = (rng.random(N) < p_adj).astype(int)
    inc = np.exp(log_inc)
    size = (eitc * rng.uniform(1500, 4500, N)
            + schc * rng.lognormal(9.2, 1.0, N)
            + (1 - eitc) * 0.08 * inc * rng.lognormal(0, 0.6, N))
    dollars = adj * size
    X = np.column_stack([eitc, schc, log_inc, refund, ded])
    # the true expected adjustment, known only because we built the
    # world: the best any model of these features could do on average
    ev = p_adj * (eitc * 3000 + schc * np.exp(9.2 + 0.5)
                  + (1 - eitc) * 0.08 * inc * np.exp(0.18))
    return X, g, adj, dollars, rng, ev


def main():
    X, g, adj, dollars, rng, ev = population()
    nrp = rng.choice(N, NRP, replace=False)
    A = LogisticRegression(max_iter=2000).fit(X[nrp], adj[nrp])
    B = LinearRegression().fit(X[nrp], dollars[nrp])
    C = HistGradientBoostingRegressor(random_state=SEED).fit(
        X[nrp], dollars[nrp])
    out = {"population": {
        "n": N, "group1_share": float(g.mean()),
        "eitc_g1": float(X[g == 1, 0].mean()),
        "eitc_g0": float(X[g == 0, 0].mean()),
        "adj_rate": float(adj.mean()),
        "mean_dollars_if_adj": float(dollars[adj == 1].mean()),
        "eitc_mean_dollars_if_adj": float(
            dollars[(adj == 1) & (X[:, 0] == 1)].mean()),
        "noneitc_mean_dollars_if_adj": float(
            dollars[(adj == 1) & (X[:, 0] == 0)].mean())},
        "rate": RATE, "models": {}}
    scores = {"A_no_change": A.decision_function(X),
              "B_dollars": B.predict(X),
              "C_dollars_gbm": C.predict(X),
              "oracle_expected_dollars": ev}
    for name, s in scores.items():
        sel, cut = select(s, RATE)
        ratio, r1, r0 = rate_ratio(sel, g)
        out["models"][name] = {
            "ratio": ratio, "rate_g1": r1, "rate_g0": r0,
            "eitc_share_selected": float(X[sel, 0].mean()),
            **yield_stats(sel, adj, dollars)}
    rnd = np.zeros(N, dtype=bool)
    rnd[rng.choice(N, int(RATE * N), replace=False)] = True
    out["models"]["random"] = {"ratio": rate_ratio(rnd, g)[0],
                               **yield_stats(rnd, adj, dollars)}
    # one selected person under model A: reason codes, counterfactual
    sA, cutA = select(scores["A_no_change"], RATE)
    cand = np.where(sA & (g == 1) & (X[:, 0] == 1))[0]
    i = int(cand[np.argsort(scores["A_no_change"][cand])[
        len(cand) // 2]])
    mean = X[nrp].mean(axis=0)
    # counterfactuals only on continuous features; a credit claimed
    # or a business run is not a fact to "move"
    bounds = {"log_income": (8.0, 14.0), "refund_k": (0.0, 12.0),
              "ded_ratio": (0.0, 1.0)}
    cont = [2, 3, 4]
    out["explain"] = {
        "x": dict(zip(NAMES, map(float, X[i]))),
        "coef": dict(zip(NAMES, map(float, A.coef_[0]))),
        "reasons": reasons(A.coef_[0], X[i], NAMES, mean),
        "score": float(scores["A_no_change"][i]), "cut": cutA,
        "counterfactual": counterfactual(
            A.coef_[0][cont], float(A.intercept_[0])
            + float(A.coef_[0][:2] @ X[i, :2]), X[i, cont], cutA,
            [NAMES[k] for k in cont], bounds)}
    (HERE / "fairness_results.json").write_text(
        json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
