"""pass^k: the chance that k independent tries all succeed (Chapter 41).

Yao and colleagues' tau-bench (arXiv 2406.12045) reports pass^k for
agents that must behave the same way every time a customer arrives.
With n trials of a task and c successes, the unbiased estimate of the
probability that k trials drawn without replacement all succeed is
C(c, k) / C(n, k). Averaged over tasks it falls as k grows unless every
task is solved every time. pass@k (any of k succeeds) is shown for
contrast: it rises with k and is the wrong measure for a desk.
"""
from math import comb
from typing import Dict, List


def pass_hat_k(n: int, c: int, k: int) -> float:
    if k > n:
        raise ValueError("k > n")
    return comb(c, k) / comb(n, k)


def pass_at_k(n: int, c: int, k: int) -> float:
    if k > n:
        raise ValueError("k > n")
    return 1 - comb(n - c, k) / comb(n, k)


def curve(results: Dict[str, List[bool]], fn=pass_hat_k) -> List[float]:
    """Mean over tasks for k = 1..n (n = fewest trials of any task)."""
    n = min(len(v) for v in results.values())
    return [sum(fn(n, sum(v[:n]), k) for v in results.values())
            / len(results) for k in range(1, n + 1)]
