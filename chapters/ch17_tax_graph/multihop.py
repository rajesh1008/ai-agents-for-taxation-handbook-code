"""Chapter 17 experiment: multi-hop questions, passages versus graph.

Twelve questions, each needing provisions reached through forms or
definitions, written with their gold provisions before the graph was
built. Ten name a form line; two (M11, M12) name none. Five conditions:

  passages          hybrid top 5 (Chapter 16)
  passages+comp     hybrid top 5 with up to two companions each
  graph, forms only link the named line, walk the return, curated edges
  graph             the same, plus one step along the statute's own edges
  graph+passages    graph first, then the passages

Metrics: complete (every gold provision present), gold recall, and the
number of provisions and words delivered.

    python -m chapters.ch17_tax_graph.multihop
"""
import json
from pathlib import Path

from levy.graph.graph import TaxGraph
from levy.graph.build import from_forms, from_statute, from_clients
from levy.graph.query import authority_for, hits, link
from levy.retrieval.uslm import full_text

HERE = Path(__file__).parent


def _provs_of_chunks(chunks, idxs):
    out = []
    for i in idxs:
        c = chunks[i]
        out.append(c.id)
    return out


def score(cands, gold):
    got = [any(hits(c, g) for c in cands) for g in gold]
    return all(got), sum(got)


def build_graph(provs):
    from levy.retrieval.hybrid import CitationGraph
    cg = CitationGraph(provs)
    tg = TaxGraph()
    dangling = from_statute(tg, provs, cg)
    from_forms(tg)
    from_clients(tg)
    return tg, cg, dangling


def run(verbose=True):
    from chapters.ch16_retrieval.run_retrieval import build
    from levy.retrieval.bm25 import BM25
    from levy.retrieval.dense import DenseIndex, Embedder
    from levy.retrieval.hybrid import companions, rrf
    gold = json.loads((HERE / "gold_multihop.json").read_text())
    provs, S, _W, _P = build(with_pubs=False)
    tg, cg, dangling = build_graph(provs)
    bm = BM25([c.text for c in S])
    de = DenseIndex([c.text for c in S], Embedder(), "S")
    by_id = {c.id: i for i, c in enumerate(S)}

    def words(pids):
        return sum(len(full_text(provs, p).split()) for p in pids if p in provs)

    rows, agg = [], {}
    for g in gold:
        hy = [i for i, _ in rrf([bm.search(g["q"], 100), de.search(g["q"], 100)])[:5]]
        passages = _provs_of_chunks(S, hy)
        comp = passages + [S[j].id for i in hy
                           for j in companions(i, S, by_id, cg, provs)]
        starts = link(g["q"], tg)
        gr, gr0 = [], []
        for s in starts:
            for f in authority_for(tg, s):
                if f.provision not in gr:
                    gr.append(f.provision)
            for f in authority_for(tg, s, statute_steps=0):
                if f.provision not in gr0:
                    gr0.append(f.provision)
        conds = {"passages": passages, "passages+comp": list(dict.fromkeys(comp)),
                 "graph, forms only": gr0, "graph": gr, "graph+passages": list(dict.fromkeys(gr + passages))}
        row = {"id": g["id"], "starts": starts}
        for name, c in conds.items():
            full, n = score(c, g["gold"])
            row[name] = {"complete": full, "gold_found": n, "of": len(g["gold"]),
                         "provisions": len(c), "words": words(c)}
            a = agg.setdefault(name, {"complete": 0, "gold_found": 0, "gold": 0,
                                      "provisions": 0, "words": 0})
            a["complete"] += full
            a["gold_found"] += n
            a["gold"] += len(g["gold"])
            a["provisions"] += len(c)
            a["words"] += row[name]["words"]
        rows.append(row)
        if verbose:
            print(g["id"], starts, {k: (v["gold_found"], v["of"]) for k, v in row.items()
                                    if isinstance(v, dict)}, flush=True)
    n = len(gold)
    summary = {k: {"complete": f"{v['complete']}/{n}",
                   "gold recall": round(v["gold_found"] / v["gold"], 3),
                   "mean provisions": round(v["provisions"] / n, 1),
                   "mean words": round(v["words"] / n)} for k, v in agg.items()}
    out = {"graph": tg.stats(), "dangling statute refs skipped": dangling,
           "summary": summary, "rows": rows}
    (HERE / "multihop_results.json").write_text(json.dumps(out, indent=1))
    if verbose:
        print(json.dumps({k: out[k] for k in ("graph", "dangling statute refs skipped",
                                              "summary")}, indent=1))
    return out


if __name__ == "__main__":
    run()
