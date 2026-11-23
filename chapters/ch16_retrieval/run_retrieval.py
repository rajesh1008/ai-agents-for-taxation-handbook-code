"""Chapter 16 experiment: recall@k on 48 research questions over the
whole of Title 26 (OLRC release point 119-142), seven ways.

Run from code/:  python -m chapters.ch16_retrieval.run_retrieval
Needs /workspace/data/usc/usc26.xml (download from uscode.house.gov) and
the IRS publication pages in /workspace/data/irs (see README).
"""
import json
import time
from pathlib import Path

from levy.retrieval.bm25 import BM25
from levy.retrieval.chunk import structural, windows
from levy.retrieval.dense import DenseIndex, Embedder
from levy.retrieval.evaluate import evaluate
from levy.retrieval.hybrid import CitationGraph, expand, rrf
from levy.retrieval.pubs import chunks_from_html
from levy.retrieval.uslm import parse

HERE = Path(__file__).parent
USC = "/workspace/data/usc/usc26.xml"
PUBS = ["p17", "p526", "p936", "p587"]


def build(with_pubs=True):
    provs = parse(USC)
    S, W = structural(provs), windows(provs)
    pubs = []
    if with_pubs:
        for p in PUBS:
            pubs += chunks_from_html(f"/workspace/data/irs/{p}.html", p)
    return provs, S, W, pubs


def run(verbose=True, rerank=True):
    gold = json.loads((HERE / "gold.json").read_text())
    qs, gs = [g["q"] for g in gold], [g["gold"] for g in gold]
    provs, S, W, pubs = build()
    emb = Embedder()
    t0 = time.time()
    SP = S + pubs
    idx = {
        "W": (W, BM25([c.text for c in W]), DenseIndex([c.text for c in W], emb, "W")),
        "S": (S, BM25([c.text for c in S]), DenseIndex([c.text for c in S], emb, "S")),
    }
    pub_dense = DenseIndex([c.text for c in pubs], emb, "P")
    t_index = time.time() - t0
    graph = CitationGraph(provs)
    by_id = {c.id: i for i, c in enumerate(S)}
    res, extra = {}, {}
    for name in ("W", "S"):
        chunks, bm, de = idx[name]
        lab = "window" if name == "W" else "structural"
        res[f"BM25, {lab}"] = (chunks, [bm.search(q, 50) for q in qs])
        res[f"Dense, {lab}"] = (chunks, [de.search(q, 50) for q in qs])
    chunks, bm, de = idx["S"]
    hyb = [rrf([bm.search(q, 100), de.search(q, 100)]) for q in qs]
    res["Hybrid (RRF), structural"] = (chunks, hyb)
    res["Hybrid + citation graph"] = (chunks, [expand(h, chunks, by_id, graph, provs)
                                              for h in hyb])
    if rerank:
        from levy.retrieval.rerank import Reranker
        rr = Reranker()
        rrk = [rr.rerank(q, h, chunks, top=30) for q, h in zip(qs, hyb)]
        res["Hybrid + rerank top 30"] = (chunks, rrk)
        res["Hybrid + rerank + graph"] = (chunks, [expand(h, chunks, by_id, graph, provs)
                                                  for h in rrk])
    table = {}
    for name, (chunks, rankings) in res.items():
        table[name] = evaluate(rankings, chunks, gs)
    # similarity is not authority: dense over statute + publications together
    import numpy as np
    pub_top1 = 0
    for q in qs:
        s_hits = idx["S"][2].search(q, 1)
        p_hits = pub_dense.search(q, 1)
        if p_hits[0][1] > s_hits[0][1]:
            pub_top1 += 1
    extra["questions where a publication outranks every statute chunk"] = pub_top1
    extra["chunks"] = {"structural": len(S), "window": len(W), "publication": len(pubs)}
    extra["graph edges"] = sum(len(v) for v in graph.out.values())
    extra["index seconds"] = round(t_index, 1)
    by_style = {}
    for name in ("BM25, structural", "Dense, structural", "Hybrid (RRF), structural"):
        first = table[name]["first"]
        for style in ("practitioner", "colloquial"):
            sel = [f for f, g in zip(first, gold) if g["style"] == style]
            by_style[f"{name} / {style}"] = sum(f is not None and f < 5 for f in sel) / len(sel)
    extra["recall@5 by question style"] = by_style
    from chapters.ch16_retrieval.analyse import all_gold_in_top
    multi = [n for n, g in enumerate(gs) if len(g) > 1]
    extra["all gold provisions in top 5 (multi-provision questions)"] = {
        name: f"{sum(all_gold_in_top(rk[n], ch, gs[n], 5) for n in multi)}/{len(multi)}"
        for name, (ch, rk) in res.items()}
    out = {"table": {k: {"recall": v["recall"], "mrr": v["mrr"], "first": v["first"]}
                     for k, v in table.items()}, "extra": extra}
    (HERE / "retrieval_results.json").write_text(json.dumps(out, indent=1))
    if verbose:
        print(f"{'condition':<28} " + " ".join(f"R@{k:<3}" for k in (1, 3, 5, 10, 20)) + "  MRR")
        for name, v in table.items():
            r = v["recall"]
            print(f"{name:<28} " + " ".join(f"{r[k]:.2f} " for k in (1, 3, 5, 10, 20))
                  + f" {v['mrr']:.3f}")
        print(json.dumps(extra, indent=1))
    return out


if __name__ == "__main__":
    run()
