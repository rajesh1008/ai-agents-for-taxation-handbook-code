"""Section 6713 civil exposure and the section 7216 ceiling (Ch. 51).

26 U.S.C. 6713(a): $250 for each disclosure or use, at most $10,000
per person per calendar year. 6713(b): $1,000 and $50,000 where the
disclosure or use is made in connection with a crime relating to the
misappropriation of another person's taxpayer identity; the two caps
apply separately. Section 7216 is criminal (knowingly or recklessly):
a fine of up to $1,000 ($100,000 where 6713(b) applies), up to one
year, or both. Counting each flow as one disclosure is an assumption,
and it is an upper bound on the civil count.
"""
from __future__ import annotations

from collections import Counter
from typing import Dict, Iterable, Tuple

BASE, BASE_CAP = 250, 10_000
ID_THEFT, ID_THEFT_CAP = 1_000, 50_000


def exposure_6713(events: Iterable[Tuple[int, bool]]) -> Dict:
    """events: (calendar year, identity-theft related) per disclosure
    or use. Returns per-year amounts with and without the caps."""
    n = Counter(events)
    years = sorted({y for y, _ in n})
    out = {}
    for y in years:
        k0, k1 = n[(y, False)], n[(y, True)]
        raw = k0 * BASE + k1 * ID_THEFT
        capped = min(k0 * BASE, BASE_CAP) + min(k1 * ID_THEFT,
                                                 ID_THEFT_CAP)
        out[y] = {"count": k0 + k1, "uncapped": raw,
                  "capped": capped}
    return out


def max_7216_fine(identity_theft: bool) -> int:
    return 100_000 if identity_theft else 1_000
