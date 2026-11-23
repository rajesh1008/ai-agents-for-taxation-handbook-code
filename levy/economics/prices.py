"""List prices per million tokens and the cost of one call (Chapter 56).

Prices are xAI's published rates as read on 22 November 2026
(docs.x.ai, pricing page last updated 10 October 2026). A prompt at or
above LONG_CONTEXT tokens is billed at the long-context rate for all
of its tokens. The Batch API takes BATCH_DISCOUNT off eligible text
models. Prices change; keep the table dated and versioned.
"""
from dataclasses import dataclass

LONG_CONTEXT = 200_000
BATCH_DISCOUNT = 0.20
PRICE_DATE = "2026-10-10"


@dataclass(frozen=True)
class Price:
    inp: float      # USD per 1M uncached input tokens
    cached: float   # USD per 1M cached input tokens
    out: float      # USD per 1M output tokens
    inp_long: float = None
    cached_long: float = None
    out_long: float = None


PRICES = {
    "grok-4.20-0309-non-reasoning": Price(1.25, 0.20, 2.50, 2.50, 0.40, 5.00),
    "grok-4.3": Price(1.25, 0.20, 2.50, 2.50, 0.40, 5.00),
    "grok-4.7": Price(2.00, 0.50, 6.00),
    "grok-build-0.1": Price(1.00, 0.20, 2.00),
}


def cost(model, inp, out, cached=0, batch=False, prices=PRICES):
    """USD for one call. inp counts all prompt tokens, cached included."""
    p = prices[model]
    if cached > inp:
        raise ValueError("cached tokens exceed prompt tokens")
    long = inp >= LONG_CONTEXT and p.inp_long is not None
    ri = p.inp_long if long else p.inp
    rc = p.cached_long if long else p.cached
    ro = p.out_long if long else p.out
    usd = ((inp - cached) * ri + cached * rc + out * ro) / 1e6
    if batch:
        usd *= 1 - BATCH_DISCOUNT
    return usd


def breakeven_cache_share(model, prices=PRICES):
    """Share of input that must be cached to halve the input bill."""
    p = prices[model]
    return 0.5 * p.inp / (p.inp - p.cached)
