"""Approved models, where they run and what they may do (Chapter 57).

Facts about the provider's models are as read from docs.x.ai on
22 November 2026: the global endpoint may route requests between
regions, so processing location is not guaranteed; the US endpoint
(us.api.x.ai) guarantees US request handling, inference, moderation and
retained request data, serves grok-4.7 and grok-4.6 only and costs 10%
more. Task approvals are Ashgrove's, from its gold-set results.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Model:
    slug: str
    where: str                 # 'cloud' or 'local'
    endpoints: frozenset       # 'global', 'us', 'box'
    tasks: frozenset           # tasks the gold sets approved it for
    reasoning: bool = False
    retired: str = None        # ISO date the provider retires the slug


CATALOGUE = {
    "grok-4.20-0309-non-reasoning": Model(
        "grok-4.20-0309-non-reasoning", "cloud", frozenset({"global"}),
        frozenset({"extract", "note", "review", "letter", "categorise"})),
    "grok-4.3": Model(
        "grok-4.3", "cloud", frozenset({"global"}),
        frozenset({"law_to_facts", "memo", "extract"}), reasoning=True),
    "grok-4.7": Model(
        "grok-4.7", "cloud", frozenset({"global", "us"}),
        frozenset(), reasoning=True),       # candidate; no approvals yet
    "qwen2.5:7b-instruct": Model(
        "qwen2.5:7b-instruct", "local", frozenset({"box"}),
        frozenset()),                        # candidate for private steps
}
ALIAS_MARKERS = ("latest", "beta", "experimental")


def is_pinned(slug):
    return not any(m in slug for m in ALIAS_MARKERS)
