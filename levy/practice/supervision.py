"""Supervision under 31 CFR 10.36 (Chapter 51).

10.36(b) disciplines those with principal authority who, through
willfulness, recklessness or gross incompetence, fail to keep adequate
procedures, fail to see they are followed, or fail to act promptly on a
pattern or practice they know or should know of. The record that makes
"should know" concrete is the review log; pattern() reads it. The
egress check finds client data going to AI services the firm has not
approved ("shadow AI").
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, List, Set


@dataclass(frozen=True)
class Review:
    preparer: str
    reviewer: str
    return_id: str
    ai_items: int          # items the agent drafted
    verified: int          # of those, verified against a source
    sources_opened: bool   # reviewer opened the evidence


def pattern(reviews: Iterable[Review], min_returns: int = 10,
            max_unverified: float = 0.05) -> Dict[str, Dict]:
    """Preparers whose unverified share of AI-drafted items exceeds
    max_unverified over at least min_returns returns."""
    agg: Dict[str, List[int]] = defaultdict(lambda: [0, 0, 0])
    for r in reviews:
        a = agg[r.preparer]
        a[0] += 1
        a[1] += r.ai_items
        a[2] += r.ai_items - r.verified
    out = {}
    for p, (n, items, unv) in agg.items():
        rate = unv / items if items else 0.0
        if n >= min_returns and rate > max_unverified:
            out[p] = {"returns": n, "items": items,
                      "unverified": unv, "rate": round(rate, 3)}
    return out


def rubber_stamps(reviews: Iterable[Review],
                  min_returns: int = 10,
                  max_share: float = 0.2) -> Dict[str, float]:
    """Reviewers who signed without opening the evidence on more than
    max_share of their returns."""
    agg: Dict[str, List[int]] = defaultdict(lambda: [0, 0])
    for r in reviews:
        agg[r.reviewer][0] += 1
        agg[r.reviewer][1] += 0 if r.sources_opened else 1
    return {k: round(b / a, 3) for k, (a, b) in agg.items()
            if a >= min_returns and b / a > max_share}


AI_HOSTS = {"chatgpt.com", "chat.openai.com", "claude.ai",
            "gemini.google.com", "grok.com", "copilot.microsoft.com",
            "perplexity.ai", "chat.deepseek.com"}


@dataclass(frozen=True)
class Egress:
    user: str
    host: str
    bytes_out: int


def shadow_ai(log: Iterable[Egress], approved: Set[str],
              min_bytes: int = 2_000) -> Dict[str, Dict]:
    """Per user, uploads above min_bytes to known AI hosts that the
    firm has not approved. Small requests (page loads) are ignored."""
    out: Dict[str, Dict] = {}
    for e in log:
        h = e.host.lower()
        base = ".".join(h.split(".")[-2:])
        hit = h in AI_HOSTS or base in AI_HOSTS
        if not hit or h in approved or e.bytes_out < min_bytes:
            continue
        u = out.setdefault(e.user, {"uploads": 0, "bytes": 0,
                                    "hosts": set()})
        u["uploads"] += 1
        u["bytes"] += e.bytes_out
        u["hosts"].add(h)
    return out
