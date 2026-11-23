"""Experiment 4: distilling the model's labels into a small classifier
(Chapter 57).

Teacher: grok-4.20's account codes for Lakeview's 579 bank lines of
2026, from Chapter 24's model-only run (replayed from the cache; a miss
raises). Student: a character n-gram logistic regression on the bank
descriptor plus the amount's sign and size band, trained on CPU in
seconds. Train on January to June, test on July to December against the
gold codes. Students:
  S1 trained on the teacher's labels (distillation)
  S2 trained on the 2025 gold history alone (501 lines)
  S3 trained on both
Each student answers ASK when its top probability is below 0.6.
The teacher's own July to December accuracy is the reference.
No model calls. Writes distil_results.json.
Run: python3 -m chapters.ch57_model_strategy.distil_exp
"""
import csv
import json
import math
from pathlib import Path

import levy.llm.client as C
from chapters.ch24_bookkeeping_agents import categorise_exp as K
from levy.bookkeeping.categorise import ASK
from levy.llm.client import LLM

HERE = Path(__file__).parent
CH24 = HERE.parent / "ch24_bookkeeping_agents"
THRESHOLD = 0.6


def _no_key():
    raise RuntimeError("cache miss: refusing to call the provider")


def features(t):
    a = float(t["amount"])
    band = int(math.log10(abs(a) + 1))
    return (f'{t["text"].upper()} SIGN{"OUT" if a < 0 else "IN"} '
            f"BAND{band}")


def student(texts, labels):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    clf = make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                        sublinear_tf=True),
        LogisticRegression(max_iter=2000, C=10.0))
    clf.fit(texts, labels)
    return clf


def answer(clf, texts):
    probs = clf.predict_proba(texts)
    out = []
    for p in probs:
        i = p.argmax()
        out.append(clf.classes_[i] if p[i] >= THRESHOLD else ASK)
    return out


def score(pred, gold):
    auto = [(p, g) for p, g in zip(pred, gold) if p != ASK]
    right = sum(p == g for p, g in auto)
    return {"n": len(gold), "auto": len(auto), "right": right,
            "wrong": len(auto) - right, "asked": len(gold) - len(auto),
            "accuracy_auto": right / len(auto) if auto else None}


def main():
    H = list(csv.DictReader(open(CH24 / "history_2025.csv")))
    F = list(csv.DictReader(open(CH24 / "bank_2026.csv")))
    C._load_xai_key = _no_key
    teach = K.model_labels(F, LLM(backend="xai", temperature=0.0,
                                  max_tokens=2500))
    tl = {t["id"]: (teach.get(t["id"]).account if teach.get(t["id"])
                    else ASK) for t in F}
    train = [t for t in F if t["date"] < "2026-07-01"]
    test = [t for t in F if t["date"] >= "2026-07-01"]
    gold = [t["gold"] for t in test]
    usable = [t for t in train if tl[t["id"]] != ASK
              and not tl[t["id"]].startswith("SPLIT")]
    teacher_train_right = sum(tl[t["id"]] == t["gold"] for t in usable)
    sets = {
        "S1 teacher labels": ([features(t) for t in usable],
                              [tl[t["id"]] for t in usable]),
        "S2 2025 gold": ([features(t) for t in H], [t["gold"] for t in H]),
        "S3 both": ([features(t) for t in usable] + [features(t) for t in H],
                    [tl[t["id"]] for t in usable] + [t["gold"] for t in H]),
    }
    out = {"train_lines": len(train), "teacher_usable": len(usable),
           "teacher_train_right": teacher_train_right,
           "test_lines": len(test),
           "teacher_test": score([tl[t["id"]] if not
                                  tl[t["id"]].startswith("SPLIT") else ASK
                                  for t in test], gold)}
    tpred = [tl[t["id"]] for t in test]
    for name, (x, y) in sets.items():
        clf = student(x, y)
        pred = answer(clf, [features(t) for t in test])
        out[name] = score(pred, gold)
        out[name]["same_wrong_as_teacher"] = sum(
            1 for p, g, q in zip(pred, gold, tpred)
            if p != ASK and p != g and p == q)
    (HERE / "distil_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
