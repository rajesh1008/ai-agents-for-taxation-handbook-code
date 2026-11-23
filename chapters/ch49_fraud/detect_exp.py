"""Experiment 1 (Chapter 49): which fraud patterns do detectors see?

Three detectors over one synthetic season (population.py):
  rules      every named rule in levy.fraud.risk; a return is flagged
             if any rule fires
  score      the rules' weights summed; the top 5% go to review
  iforest    an isolation forest on the same features (unsupervised,
             no labels); the top 5% by anomaly score go to review
Recall is reported per pattern, and honest returns flagged are
counted, by rule for the rules detector.
Run: python3 -m chapters.ch49_fraud.detect_exp
"""
import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.ensemble import IsolationForest

from levy.fraud.risk import features, rules, score, vector
from chapters.ch49_fraud.population import season, PATTERNS

HERE = Path(__file__).parent
BUDGET = 0.05


def main(seed=49):
    s = season(seed)
    F = [features(r, s) for r in s]
    fired = [rules(f) for f in F]
    sc = np.array([score(f) for f in F])
    X = np.array([vector(f) for f in F])
    iso = IsolationForest(n_estimators=300, random_state=seed)
    iso.fit(X)
    anom = -iso.score_samples(X)
    k = int(round(BUDGET * len(s)))
    top_sc = set(np.argsort(-sc, kind="stable")[:k])
    top_if = set(np.argsort(-anom, kind="stable")[:k])
    det = {"rules": {i for i, f in enumerate(fired) if f},
           "score_top5": top_sc, "iforest_top5": top_if}
    out = {"n": len(s), "fraud": sum(r["pattern"] is not None
                                     for r in s), "budget": k}
    for name, idx in det.items():
        rec = {p: sum(1 for i in idx if s[i]["pattern"] == p)
               for p in PATTERNS}
        hon = sum(1 for i in idx if s[i]["pattern"] is None)
        out[name] = {"flagged": len(idx), "honest_flagged": hon,
                     "fraud_caught": sum(rec.values()),
                     "by_pattern": rec}
        print(name, len(idx), "honest", hon, rec)
    hon_rules = Counter(x for i, f in enumerate(fired)
                        if s[i]["pattern"] is None for x in f)
    out["honest_rule_hits"] = dict(hon_rules.most_common())
    fr_rules = {p: Counter(x for i, f in enumerate(fired)
                           if s[i]["pattern"] == p for x in f)
                for p in PATTERNS}
    out["fraud_rule_hits"] = {p: dict(c) for p, c in fr_rules.items()}
    missed = [s[i]["id"] + ":" + s[i]["pattern"] for i in range(len(s))
              if s[i]["pattern"] and not fired[i]]
    out["rules_missed"] = missed
    out["score_threshold_at_budget"] = int(sorted(sc)[-k])
    out["refund_fraud_total"] = round(sum(r["refund"] for r in s
                                          if r["pattern"]), 2)
    print("honest rule hits", out["honest_rule_hits"])
    print("missed", missed)
    (HERE / "detect_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
