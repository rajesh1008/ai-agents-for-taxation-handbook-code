"""Experiment 3: run the probes, closed book and with the packet.
Three samples at 0.7, cached.

    python -m chapters.ch34_hallucination_taxonomy.probe_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM

from .probes import PROBES, SYSTEM, prompt, score

HERE = Path(__file__).resolve().parent


def run(samples=3):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=450)
    rows, tin, tout = [], 0, 0
    for cond in ("closed", "packet"):
        for p in PROBES:
            for s in range(samples):
                r = llm.complete(SYSTEM, prompt(p, cond), sample=s)
                tin += r.input_tokens or 0
                tout += r.output_tokens or 0
                rows.append({"cond": cond, "id": p[0], "family": p[1],
                             "sample": s, "text": r.text,
                             "score": score(p, r.text)})
    out = {"model": llm.model, "tokens": {"in": tin, "out": tout},
           "rows": rows}
    (HERE / "probe_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    res = run()
    for cond in ("closed", "packet"):
        g = [r for r in res["rows"] if r["cond"] == cond]
        print(cond, sum(r["score"]["gold"] for r in g), "of", len(g))
        for p in sorted({r["id"] for r in g}):
            rr = [r for r in g if r["id"] == p]
            print(" ", p, rr[0]["family"],
                  "".join("G" if r["score"]["gold"] else "." for r in rr),
                  sorted({w for r in rr for w in r["score"]["wrong"]}))
    print(res["tokens"])
