"""Second look at the experiment: equal text budgets, complete answers
and the misses. No reranker, so it runs in a minute from the caches.

    python -m chapters.ch16_retrieval.analyse
"""
import json
from pathlib import Path

from levy.retrieval.bm25 import BM25
from levy.retrieval.dense import DenseIndex, Embedder
from levy.retrieval.evaluate import hits_gold
from levy.retrieval.hybrid import CitationGraph, companions, expand, rrf

from .run_retrieval import build

HERE = Path(__file__).parent
BUDGETS = (500, 1000, 2000)


def first_within_budget(ranking, chunks, gold, budget):
    used = 0
    for i, _ in ranking:
        used += len(chunks[i].text.split())
        if used > budget:
            return False
        if hits_gold(chunks[i], gold):
            return True
    return False


def all_gold_in_top(ranking, chunks, gold, k):
    """Every gold provision hit within the top k (multi-provision answers)."""
    top = [chunks[i] for i, _ in ranking[:k]]
    return all(any(hits_gold(c, [g]) for c in top) for g in gold)


def run(verbose=True):
    gold = json.loads((HERE / "gold.json").read_text())
    qs, gs = [g["q"] for g in gold], [g["gold"] for g in gold]
    provs, S, W, _P = build(with_pubs=False)
    emb = Embedder()
    out = {"budget": {}, "complete@5": {}, "misses": {}}
    ranks = {}
    for name, ch in (("window", W), ("structural", S)):
        bm = BM25([c.text for c in ch])
        de = DenseIndex([c.text for c in ch], emb, name[0].upper())
        ranks[f"BM25, {name}"] = (ch, [bm.search(q, 100) for q in qs])
        ranks[f"Dense, {name}"] = (ch, [de.search(q, 100) for q in qs])
        ranks[f"Hybrid, {name}"] = (ch, [rrf([a, b]) for a, b in
                                        zip(ranks[f"BM25, {name}"][1],
                                            ranks[f"Dense, {name}"][1])])
    graph = CitationGraph(provs)
    by_id = {c.id: i for i, c in enumerate(S)}
    ranks["Hybrid + graph, structural"] = (S, [expand(h, S, by_id, graph, provs)
                                               for h in ranks["Hybrid, structural"][1]])
    multi = [n for n, g in enumerate(gs) if len(g) > 1]
    for name, (ch, rk) in ranks.items():
        out["budget"][name] = {b: sum(first_within_budget(r, ch, g, b)
                                      for r, g in zip(rk, gs)) / len(gs)
                               for b in BUDGETS}
        out["complete@5"][name] = f"{sum(all_gold_in_top(rk[n], ch, gs[n], 5) for n in multi)}/{len(multi)}"
        out["misses"][name] = [gold[n]["id"] for n, (r, g) in enumerate(zip(rk, gs))
                               if not any(hits_gold(ch[i], g) for i, _ in r[:5])]
    # companions: dependencies delivered beside the top 5, not ranked
    hy = ranks["Hybrid, structural"][1]
    comp = 0
    for n in multi:
        top = [i for i, _ in hy[n][:5]]
        ctx = top + [j for i in top for j in companions(i, S, by_id, graph, provs)]
        comp += all(any(hits_gold(S[i], [g]) for i in ctx) for g in gs[n])
    out["complete@5 with companions"] = f"{comp}/{len(multi)}"
    words = [sum(len(S[i].text.split()) for i in
                 [i for i, _ in hy[n][:5]] +
                 [j for i, _ in hy[n][:5] for j in companions(i, S, by_id, graph, provs)])
             for n in range(len(gs))]
    out["mean words, top 5 + companions"] = round(sum(words) / len(words))
    out["mean words, top 5"] = round(sum(sum(len(S[i].text.split()) for i, _ in r[:5])
                                         for r in hy) / len(hy))
    # the R01 story: where does 164(b)(7) appear?
    r01 = next(n for n, g in enumerate(gold) if g["id"] == "R01")
    def pos(rk, pid):
        return next((p for p, (i, _) in enumerate(rk) if S[i].id == pid), None)
    r1top = [i for i, _ in hy[r01][:10]]
    out["R01 companions of 164(b)(6)"] = [S[j].id for j in companions(
        by_id["us/irc/164/b/6"], S, by_id, graph, provs)]
    out["R01"] = {name: {"164/b/6": pos(ranks[name][1][r01], "us/irc/164/b/6"),
                         "164/b/7": pos(ranks[name][1][r01], "us/irc/164/b/7")}
                  for name in ("Hybrid, structural", "Hybrid + graph, structural")}
    (HERE / "analysis_results.json").write_text(json.dumps(out, indent=1))
    if verbose:
        print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    run()
