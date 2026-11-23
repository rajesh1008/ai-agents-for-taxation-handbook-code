"""Similarity is not authority.

A retrieved chunk carries two numbers: how similar it is to the
question, and what kind of source it is. Levy keeps them apart. Ranking
for an answer's citations uses authority first: a publication may be
shown to explain a provision, and never cited as the basis for it.
"""
from __future__ import annotations

RANK = {"statute": 0, "regulation": 1, "ruling": 2, "case": 3,
        "publication": 9, "form_instructions": 9}


def citable(hits, chunks, k: int = 5):
    """Top-k chunks that may support a position, in retrieval order,
    skipping non-authority; explanations are returned separately."""
    cite, explain = [], []
    for i, s in hits:
        (cite if RANK.get(chunks[i].kind, 9) < 9 else explain).append((i, s))
    return cite[:k], explain[:k]
