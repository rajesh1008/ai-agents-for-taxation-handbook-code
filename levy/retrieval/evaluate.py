"""Measuring retrieval: recall at k against a gold set of provisions.

A retrieved chunk *hits* a gold provision if its text includes the
provision or a part of it: the chunk's `covers` lists every provision
whose own words are inside it. A section's lead-in chunk does not hit
164(b)(6) merely because 164(b)(6) is in the same section. Recall@k is the share of questions
with at least one gold provision hit in the top k; MRR averages 1/rank
of the first hit.
"""
from __future__ import annotations


def hits_gold(chunk, gold) -> bool:
    for g in gold:
        for c in chunk.covers or (chunk.id,):
            if c == g or c.startswith(g + "/"):
                return True
    return False


def evaluate(results, chunks, gold_sets, ks=(1, 3, 5, 10, 20)):
    """results: list of rankings [(chunk_index, score)], one per question."""
    rec = {k: 0 for k in ks}
    mrr = 0.0
    first = []
    for ranking, gold in zip(results, gold_sets):
        rank = next((r for r, (i, _) in enumerate(ranking)
                     if hits_gold(chunks[i], gold)), None)
        first.append(rank)
        if rank is not None:
            mrr += 1.0 / (rank + 1)
            for k in ks:
                rec[k] += rank < k
    n = len(gold_sets)
    return {"recall": {k: rec[k] / n for k in ks}, "mrr": mrr / n, "first": first}
