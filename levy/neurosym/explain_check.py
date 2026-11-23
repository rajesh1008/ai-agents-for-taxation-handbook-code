"""Check an explanation against the pack's trace: no number may be invented.

The explainer model writes from the facts and the trace and is told to
compute nothing. This check lists every number in its text that appears
neither in the facts nor in the trace. Years and small counts (0-10) are
allowed, because "2025" and "two boxes" are not amounts.
"""
from __future__ import annotations

import re
from decimal import Decimal
from typing import Iterable, List

NUM = re.compile(r"\$?\d[\d,]*(?:\.\d+)?%?")


def numbers(text: str) -> List[Decimal]:
    out = []
    for m in NUM.findall(text):
        raw = m.replace("$", "").replace(",", "")
        pct = raw.endswith("%")
        raw = raw.rstrip("%")
        try:
            v = Decimal(raw)
        except Exception:
            continue
        out.append(v / 100 if pct else v)
    return out


def invented(explanation: str, allowed: Iterable) -> List[Decimal]:
    ok = {Decimal(str(a)) for a in allowed}
    bad = []
    for v in numbers(explanation):
        if v in ok or (v == v.to_integral() and 0 <= v <= 10) or 1900 <= v <= 2100:
            continue
        if v not in bad:
            bad.append(v)
    return bad
