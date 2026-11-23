"""Experiment 2: does the source say that? (Chapter 36)

57 claim-source pairs (pairs.py), three judges: lexical overlap, model
v1 (yes/no) and model v2 (three-way with a quote that must be in the
source). Three samples each at temperature 0.7.

    python -m chapters.ch36_citations_verifiers.entail_exp
"""
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from levy.llm.client import LLM
from levy.verify import entail
from .pairs import INFERENCE, all_pairs

HERE = Path(__file__).resolve().parent
SAMPLES = (0, 1, 2)


def run(verbose=True):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=300)
    pairs = all_pairs()
    jobs = [(p, v, s) for p in pairs for v in ("v1", "v2") for s in SAMPLES]

    def one(job):
        p, v, s = job
        return entail.judge(llm, p["claim"], p["source"], v, s)

    with ThreadPoolExecutor(8) as ex:
        outs = list(ex.map(one, jobs))
    rows = {p["id"]: {**{k: p[k] for k in ("id", "q", "kind", "cite", "gold")},
                      "lexical": entail.lexical(p["claim"], p["source"]),
                      "v1": [], "v2": []} for p in pairs}
    tok = Counter()
    for (p, v, s), o in zip(jobs, outs):
        tok[v + "_in"] += o["tokens"][0]
        tok[v + "_out"] += o["tokens"][1]
        rows[p["id"]][v].append({k: o[k] for k in o if k != "tokens"})
    res = {"model": llm.model, "rows": list(rows.values()),
           "tokens": dict(tok), "summary": summary(list(rows.values()))}
    (HERE / "entail_results.json").write_text(json.dumps(res, indent=1,
                                                          ensure_ascii=False))
    if verbose:
        print(json.dumps(res["summary"], indent=1), dict(tok))
    return res


def _acc(rows, get):
    """Per judgement: false accepts (gold no, accepted) and false rejects."""
    c = Counter()
    for r in rows:
        for a in get(r):
            c[("accept" if a else "reject", r["gold"])] += 1
    return {"false_accept": c[("accept", "no")],
            "true_accept": c[("accept", "yes")],
            "false_reject": c[("reject", "yes")],
            "true_reject": c[("reject", "no")]}


def summary(rows):
    out = {}
    by_kind = {}
    for name, get in (
            ("lexical", lambda r: [r["lexical"]["verdict"] == "supported"]),
            ("v1", lambda r: [x["accepted"] for x in r["v1"]]),
            ("v2", lambda r: [x["accepted"] for x in r["v2"]]),
            ("v2_without_quote_check",
             lambda r: [x["verdict"] == "supported" for x in r["v2"]])):
        out[name] = _acc(rows, get)
        by_kind[name] = {k: _acc([r for r in rows if r["kind"] == k], get)
                         for k in ("real", "support", "neighbour",
                                   "contradicted")}
    out["by_kind"] = by_kind
    out["v2_verdicts"] = dict(Counter(f"{r['kind']}:{x['verdict']}" for r in rows
                                      for x in r["v2"]).most_common())
    out["v2_disagree_items"] = [r["id"] for r in rows
                                if len({x["accepted"] for x in r["v2"]}) > 1]
    out["inference_items"] = {r["id"]: [x["verdict"] for x in r["v2"]]
                              for r in rows if r["q"] in INFERENCE
                              and r["kind"] == "support"}
    return out


if __name__ == "__main__":
    run()
