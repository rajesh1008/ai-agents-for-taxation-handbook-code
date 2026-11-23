"""Intervals and comparisons for small evaluation sets (Chapter 42).

Rates are successes (or failures) out of n. Three intervals for one
proportion: Wald (the textbook normal one, shown because it fails),
Wilson (score interval; Wilson 1927) and Clopper-Pearson (exact,
conservative; 1934). With zero events the rule of three gives an
approximate 95% upper bound of 3/n. McNemar's exact test compares two
systems on the same items using only the discordant pairs.
"""
from math import sqrt
from typing import Dict, List, Sequence, Tuple

from scipy.stats import beta, binomtest, norm

Interval = Tuple[float, float]


def _z(conf: float) -> float:
    return float(norm.ppf(1 - (1 - conf) / 2))


def wald(k: int, n: int, conf: float = 0.95) -> Interval:
    p = k / n
    h = _z(conf) * sqrt(p * (1 - p) / n)
    return max(0.0, p - h), min(1.0, p + h)


def wilson(k: int, n: int, conf: float = 0.95) -> Interval:
    z = _z(conf)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def clopper_pearson(k: int, n: int, conf: float = 0.95) -> Interval:
    a = 1 - conf
    lo = 0.0 if k == 0 else float(beta.ppf(a / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - a / 2, k + 1, n - k))
    return lo, hi


def rule_of_three(n: int) -> float:
    """Approximate 95% upper bound on a rate when 0 of n failed."""
    return 3 / n


def n_for_zero_failures(max_rate: float, conf: float = 0.95) -> int:
    """Smallest n such that 0 failures in n shows rate < max_rate
    (exact: (1 - max_rate)^n <= 1 - conf)."""
    n = 1
    while (1 - max_rate) ** n > 1 - conf:
        n += 1
    return n


def coverage(method, n: int, p: float, sims: int = 20000,
             seed: int = 0, conf: float = 0.95) -> float:
    """Share of simulated samples whose interval contains p."""
    import random
    rng = random.Random(seed)
    hit = 0
    for _ in range(sims):
        k = sum(rng.random() < p for _ in range(n))
        lo, hi = method(k, n, conf)
        hit += lo <= p <= hi
    return hit / sims


def mcnemar(a: Sequence[bool], b: Sequence[bool]) -> Dict:
    """Exact McNemar test on paired pass/fail results for the same
    items. Returns the discordant counts and a two-sided p-value."""
    if len(a) != len(b):
        raise ValueError("paired results must have equal length")
    only_a = sum(1 for x, y in zip(a, b) if x and not y)
    only_b = sum(1 for x, y in zip(a, b) if y and not x)
    m = only_a + only_b
    p = 1.0 if m == 0 else binomtest(only_a, m, 0.5).pvalue
    return {"only_a": only_a, "only_b": only_b, "p": float(p)}


def paired_bootstrap(a: Dict[str, List[bool]], b: Dict[str, List[bool]],
                     draws: int = 10000, seed: int = 0,
                     conf: float = 0.95) -> Dict:
    """Difference in pass rate (b - a), resampling items with
    replacement. Each item may have several runs per arm; an item's
    rate is the mean over its runs. Items are the unit, because runs of
    the same item are not independent."""
    import random
    rng = random.Random(seed)
    ids = sorted(set(a) & set(b))
    ra = {i: sum(a[i]) / len(a[i]) for i in ids}
    rb = {i: sum(b[i]) / len(b[i]) for i in ids}
    point = sum(rb[i] - ra[i] for i in ids) / len(ids)
    vals = []
    for _ in range(draws):
        s = [rng.choice(ids) for _ in ids]
        vals.append(sum(rb[i] - ra[i] for i in s) / len(s))
    vals.sort()
    lo = vals[int((1 - conf) / 2 * draws)]
    hi = vals[int((1 + conf) / 2 * draws) - 1]
    return {"diff": point, "lo": lo, "hi": hi}
