"""Property-based testing for rule packs, standard library only.

`forall` draws random cases from a generator with a fixed seed, checks a
property, and on failure tries to shrink the counterexample by halving
money amounts, so the report shows a small case. Hypothesis does this
better; this keeps Levy's core free of dependencies.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from decimal import Decimal
from typing import Callable, Dict, Optional

from ..core.money import D, ZERO
from .factgraph import Graph


@dataclass
class Counterexample:
    case: dict
    message: str


def household(rng: random.Random, status=None) -> Dict:
    """A random in-scope 1040 (wages, interest, dividends, standard deduction)."""
    od = D(rng.choice([0, 0, rng.randrange(0, 40000)]))
    return {"/filingStatus": status or rng.choice(["single", "mfj", "mfs", "hoh", "qss"]),
            "/w2Box1Total": D(rng.randrange(0, 900000)) + D(rng.randrange(100)) / 100,
            "/otherWages": ZERO, "/taxableInterest": D(rng.randrange(0, 20000)),
            "/ordinaryDividends": od,
            "/qualifiedDividends": (od * D(rng.randrange(0, 101)) / 100).quantize(D(1)),
            "/retirementIncome": ZERO, "/capitalGain": ZERO, "/qdcgNetGain": ZERO,
            "/schedule1Income": ZERO, "/adjustments": ZERO,
            "/canBeClaimedAsDependent": False, "/spouseItemizesSeparately": False,
            "/dualStatusAlien": False, "/agedBlindBoxes": 0,
            "/electsToItemize": False, "/qbiDeduction": ZERO, "/schedule1A": ZERO}


def _shrink(case, prop):
    best = dict(case)
    for _ in range(40):
        improved = False
        for k, v in best.items():
            if isinstance(v, Decimal) and v > 1:
                trial = dict(best)
                trial[k] = (v / 2).quantize(D(1))
                if prop(trial) is not None:
                    best, improved = trial, True
        if not improved:
            break
    return best


def forall(gen: Callable[[random.Random], dict],
           prop: Callable[[dict], Optional[str]], n: int = 300,
           seed: int = 2027) -> Optional[Counterexample]:
    """prop returns None when the property holds, or a message."""
    rng = random.Random(seed)
    for _ in range(n):
        case = gen(rng)
        msg = prop(case)
        if msg is not None:
            small = _shrink(case, prop)
            return Counterexample(small, prop(small))
    return None


def value(d, case, path):
    r = Graph(d, case).get(path)
    if not r.complete:
        raise AssertionError(f"{path} incomplete for a fully specified case")
    return r.value
