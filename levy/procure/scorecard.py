"""A black-box scorecard for a vendor's tax-AI product (Chapter 61).

The firm never sees inside the product. It sees outputs for documents
it chose, and it knows the right answers because they are its own gold
set. Everything here works on per-document rows:
  {"id": str, "right": bool, "check_ok": bool, "slice": str}
'right' is the firm's scoring against truth. 'check_ok' is whether the
output passed the firm's own independent check, so a row that is wrong
with check_ok True is a silent error: the dangerous kind.
"""
import random
from typing import Dict, List, Sequence

from levy.evals.stats import mcnemar, n_for_zero_failures, wilson


def card(rows: Sequence[Dict], conf: float = 0.95) -> Dict:
    """Totals, an interval, silent errors and a per-slice breakdown."""
    n = len(rows)
    if n == 0:
        raise ValueError("no rows")
    k = sum(r["right"] for r in rows)
    lo, hi = wilson(k, n, conf)
    silent = sum(1 for r in rows if not r["right"] and r["check_ok"])
    caught = sum(1 for r in rows if not r["right"] and not r["check_ok"])
    slices = {}
    for r in rows:
        s = slices.setdefault(r.get("slice", "all"), [0, 0])
        s[0] += r["right"]
        s[1] += 1
    return {"n": n, "right": k, "rate": k / n, "lo": lo, "hi": hi,
            "silent": silent, "caught": caught,
            "slices": {s: {"right": a, "n": b, "rate": a / b}
                       for s, (a, b) in sorted(slices.items())}}


def supports_claim(k: int, n: int, claimed: float,
                   conf: float = 0.95) -> Dict:
    """Does k right of n support 'accuracy of at least claimed'?
    It does when the Wilson lower bound clears the claim. Also returns
    the smallest error-free sample that could support it."""
    lo, _ = wilson(k, n, conf)
    return {"lower": lo, "supported": lo >= claimed,
            "n_needed_if_perfect": n_for_zero_failures(1 - claimed, conf)}


def demo_odds(rows: Sequence[Dict], size: int, pool: str = None,
              draws: int = 10000, seed: int = 0) -> float:
    """Chance that a demonstration of `size` documents drawn at random
    (from one slice if pool is given) shows no error at all."""
    items = [r for r in rows if pool is None or r.get("slice") == pool]
    if size > len(items):
        raise ValueError("demo larger than pool")
    rng = random.Random(seed)
    perfect = 0
    for _ in range(draws):
        perfect += all(r["right"] for r in rng.sample(items, size))
    return perfect / draws


def rank_stability(a: Sequence[Dict], b: Sequence[Dict], size: int,
                   draws: int = 10000, seed: int = 0) -> Dict:
    """Two products scored on the same documents. Draw `size`
    documents with replacement; how often does the sample put a ahead,
    level, or behind? Items are the unit, so pairs stay paired."""
    if [r["id"] for r in a] != [r["id"] for r in b]:
        raise ValueError("rows must be paired by id, in the same order")
    rng = random.Random(seed)
    idx = range(len(a))
    ahead = level = 0
    for _ in range(draws):
        s = [rng.choice(idx) for _ in range(size)]
        ka = sum(a[i]["right"] for i in s)
        kb = sum(b[i]["right"] for i in s)
        ahead += ka > kb
        level += ka == kb
    return {"size": size, "a_ahead": ahead / draws,
            "level": level / draws,
            "b_ahead": (draws - ahead - level) / draws}


def compare(a: Sequence[Dict], b: Sequence[Dict]) -> Dict:
    """Exact McNemar on the paired results."""
    if [r["id"] for r in a] != [r["id"] for r in b]:
        raise ValueError("rows must be paired by id, in the same order")
    return mcnemar([r["right"] for r in a], [r["right"] for r in b])
