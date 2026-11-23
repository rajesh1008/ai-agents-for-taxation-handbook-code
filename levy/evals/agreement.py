"""Agreement between two annotators (Chapter 39).

Cohen's kappa corrects raw agreement for the agreement two annotators
would reach by chance given how often each says each label (Cohen
1960). Raw agreement flatters a rare-failure set: an annotator who
passes everything agrees with a 90%-pass gold set 90% of the time.
"""
from collections import Counter
from typing import Dict, Hashable, Sequence


def raw(a: Sequence[Hashable], b: Sequence[Hashable]) -> float:
    if len(a) != len(b) or not a:
        raise ValueError("need two equal, non-empty label lists")
    return sum(x == y for x, y in zip(a, b)) / len(a)


def kappa(a: Sequence[Hashable], b: Sequence[Hashable]) -> float:
    """Cohen's kappa. Returns 1.0 when both annotators use one label
    and agree everywhere (chance agreement is then 1)."""
    po = raw(a, b)
    n = len(a)
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    if pe == 1:
        return 1.0
    return (po - pe) / (1 - pe)


def confusion(gold: Sequence[bool], pred: Sequence[bool]) -> Dict:
    """Counts with failure as the positive class."""
    tp = sum(g and p for g, p in zip(gold, pred))
    fn = sum(g and not p for g, p in zip(gold, pred))
    fp = sum(p and not g for g, p in zip(gold, pred))
    tn = len(gold) - tp - fn - fp
    return {"tp": tp, "fn": fn, "fp": fp, "tn": tn,
            "recall": tp / (tp + fn) if tp + fn else None,
            "precision": tp / (tp + fp) if tp + fp else None}
