"""Experiment 4: seeds, temperature and reproducibility.

Six Experiment 2 cases in the answer_first format, five calls each in
three settings: temperature 0; temperature 0.7; temperature 0.7 with
seed 7 sent to the API. Each call is a separate request (the sample
index only changes the cache key). Counted: distinct texts, distinct
headline amounts, and headlines equal to the engine.

    python -m chapters.ch35_arithmetic.repro_exp
"""
import json
from pathlib import Path

from levy.correctness.detect import headline_amount
from levy.core.money import D
from levy.llm.client import LLM

from .arith_exp import FORMATS, SYSTEM, cases, packet, question

HERE = Path(__file__).resolve().parent
IDS = ["A01", "A04", "A11", "A14", "A21", "A23"]
SETTINGS = {"t0": (0.0, None), "t07": (0.7, None), "t07_seed7": (0.7, 7)}


def run(n=5):
    cs = {c["id"]: c for c in cases()}
    rows, tin, tout = [], 0, 0
    for name, (temp, seed) in SETTINGS.items():
        llm = LLM(backend="xai", temperature=temp, max_tokens=900,
                  seed=seed)
        for cid in IDS:
            c = cs[cid]
            p = f"{packet(c)}\n\n{question(c)}\n\n{FORMATS['answer_first']}"
            for s in range(n):
                r = llm.complete(SYSTEM, p, sample=s)
                if not r.cached:
                    tin += r.input_tokens or 0
                    tout += r.output_tokens or 0
                rows.append({"setting": name, "id": cid, "sample": s,
                             "text": r.text, "cached": r.cached})
    out = {"tokens_new": {"in": tin, "out": tout}, "rows": rows,
           "summary": summary(rows, cs)}
    (HERE / "repro_results.json").write_text(json.dumps(out, indent=1))
    return out


def summary(rows, cs):
    out = {}
    for name in SETTINGS:
        d = {"distinct_texts": 0, "distinct_headlines": 0, "right": 0,
             "calls": 0, "all_identical_cases": 0}
        for cid in IDS:
            rs = [r for r in rows if r["setting"] == name and r["id"] == cid]
            texts = {r["text"] for r in rs}
            heads = {str(headline_amount(r["text"])) for r in rs}
            d["distinct_texts"] += len(texts)
            d["distinct_headlines"] += len(heads)
            d["all_identical_cases"] += len(texts) == 1
            d["right"] += sum(headline_amount(r["text"]) == D(cs[cid]["gold"])
                              for r in rs)
            d["calls"] += len(rs)
        out[name] = d
    return out


if __name__ == "__main__":
    d = run()
    print(json.dumps(d["summary"], indent=1), d["tokens_new"])
