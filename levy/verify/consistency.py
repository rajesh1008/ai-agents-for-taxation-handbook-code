"""Self-consistency, pass@k, pass^k and calibration (Chapter 36).

With n samples of which c are right, the unbiased estimates are
  pass@k = 1 - C(n-c, k) / C(n, k)   at least one of k draws right
  pass^k = C(c, k) / C(n, k)         all k draws right
pass@k is what a demo shows; pass^k is what a client season feels,
because the same question is asked again next week (Yao et al., 2024).
"""
from collections import Counter
from math import comb
from typing import Dict, Iterable, List, Sequence, Tuple


def pass_at(n: int, c: int, k: int) -> float:
    return 1.0 - comb(n - c, k) / comb(n, k)


def pass_hat(n: int, c: int, k: int) -> float:
    return comb(c, k) / comb(n, k)


def majority(answers: Sequence[str]) -> Tuple[str, float]:
    """Modal answer and its share; ties go to the first seen."""
    c = Counter(answers)
    top = max(c.values())
    first = next(a for a in answers if c[a] == top)
    return first, top / len(answers)


BINS = ((0, 60), (60, 80), (80, 90), (90, 95), (95, 101))


def calibration(pairs: Iterable[Tuple[float, bool]],
                bins=BINS) -> List[Dict]:
    """pairs of (stated confidence 0-100, right)."""
    out = []
    pairs = list(pairs)
    for lo, hi in bins:
        sel = [(c, r) for c, r in pairs if lo <= c < hi]
        if sel:
            out.append({"bin": f"{lo}-{min(hi, 100)}", "n": len(sel),
                        "mean_conf": round(sum(c for c, _ in sel) /
                                           len(sel), 1),
                        "accuracy": round(100 * sum(r for _, r in sel) /
                                          len(sel), 1)})
    return out


def ece(pairs: Iterable[Tuple[float, bool]], bins=BINS) -> float:
    pairs = list(pairs)
    tot = 0.0
    for b in calibration(pairs, bins):
        tot += b["n"] * abs(b["mean_conf"] - b["accuracy"])
    return round(tot / max(1, len(pairs)), 1)


def selective(items: Iterable[Tuple[float, bool]], threshold: float):
    """Answer only when the score reaches the threshold."""
    items = list(items)
    kept = [r for s, r in items if s >= threshold]
    return {"threshold": threshold, "answered": len(kept),
            "of": len(items), "right": sum(kept),
            "wrong": len(kept) - sum(kept)}
