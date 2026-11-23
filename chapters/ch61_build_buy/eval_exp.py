"""Experiment 2: scoring products you cannot see inside (Chapter 61).

No vendor's product runs in this book's sandbox, and inventing vendor
results is not allowed. So five configurations whose per-document
answers are already cached stand in for five products, labelled P1-P5:
  P1 grok-4.20 (Ch56), P2 grok-4.3 (Ch56), P3 qwen2.5 7B (Ch57),
  P4 qwen2.5 3B (Ch57), P5 llama3.2 1B (Ch57).
The firm sees only outputs. Documents: the 72 of Chapter 56 (57 clean,
15 messy) and, for P1 and P4, the 120 all-messy documents of Chapter
58 (seed 5801). Replays the cache only: live calls are disabled.
Writes eval_results.json.
Run: python3 -m chapters.ch61_build_buy.eval_exp
"""
import json
from pathlib import Path

from levy.llm import client as C


def _no_live(*a, **k):
    raise RuntimeError("cache only")


C.LLM._ollama = _no_live
C.LLM._xai = _no_live

from chapters.ch56_economics.docs import build  # noqa: E402
from chapters.ch56_economics.extract import (SYSTEM, check,  # noqa: E402
                                             correct, prompt, read_json,
                                             schema)
from levy.evals.stats import wilson  # noqa: E402
from levy.procure.scorecard import (card, compare, demo_odds,  # noqa: E402
                                    rank_stability, supports_claim)

HERE = Path(__file__).parent
PRODUCTS = {"P1": ("grok-4.20-0309-non-reasoning", "xai"),
            "P2": ("grok-4.3", "xai"),
            "P3": ("qwen2.5:7b-instruct", "ollama"),
            "P4": ("qwen2.5:3b-instruct", "ollama"),
            "P5": ("llama3.2-1b:latest", "ollama")}


def rows_for(model, backend, docs, tag):
    out = []
    for i, d in enumerate(docs):
        llm = C.LLM(backend=backend, model=model, temperature=0.0,
                    max_tokens=300, response_format=schema(d["kind"]))
        a = read_json(llm.complete(SYSTEM, prompt(d)).text)
        out.append({"id": f"{tag}{i:03d}", "right": bool(correct(d, a)),
                    "check_ok": bool(check(d["kind"], a)),
                    "slice": "messy" if d["messy"] else "clean",
                    "kind": d["kind"]})
    return out


def main():
    docs = build()
    docs2 = build(seed=5801, n=40, messy_share=1.0)
    rows = {p: rows_for(m, b, docs, "A") for p, (m, b) in PRODUCTS.items()}
    res = {"products": {p: m for p, (m, _) in PRODUCTS.items()},
           "set": {"n": len(docs),
                   "messy": sum(d["messy"] for d in docs)}}
    res["cards"] = {p: card(r) for p, r in rows.items()}
    res["by_kind"] = {}
    for p, r in rows.items():
        kinds = {}
        for x in r:
            k = kinds.setdefault(x["kind"], [0, 0])
            k[0] += x["right"]
            k[1] += 1
        res["by_kind"][p] = kinds
    # demonstrations: ten documents, from clean only or from all
    res["demo"] = {p: {"clean10": demo_odds(r, 10, "clean"),
                       "any10": demo_odds(r, 10),
                       "messy10": demo_odds(r, 10, "messy")}
                   for p, r in rows.items()}
    # claims: 'at least 99% accurate'
    res["claim99"] = {p: supports_claim(c["right"], c["n"], 0.99)
                      for p, c in res["cards"].items()}
    res["claim95"] = {p: supports_claim(c["right"], c["n"], 0.95)
                      for p, c in res["cards"].items()}
    # paired comparisons and how big a sample ranks them reliably
    res["pairs"] = {f"{a}-{b}": compare(rows[a], rows[b])
                    for a, b in (("P1", "P2"), ("P1", "P3"),
                                 ("P3", "P4"), ("P1", "P4"))}
    res["stability"] = {f"{a}-{b}": [rank_stability(rows[a], rows[b], n)
                                     for n in (10, 25, 50, 100, 200)]
                        for a, b in (("P1", "P3"), ("P3", "P4"))}
    # a harder, all-messy set for two of them
    hard = {p: rows_for(*PRODUCTS[p], docs2, "B") for p in ("P1", "P4")}
    res["hard"] = {p: card(r) for p, r in hard.items()}
    res["hard_pair"] = compare(hard["P1"], hard["P4"])
    # pilot sizing: seeded errors in the vendor's output, and the
    # interval on the catch rate the firm's checks would show
    res["pilot_seeds"] = {n: {r: [round(x, 3) for x in wilson(round(n * r), n)]
                              for r in (0.5, 0.9)}
                          for n in (10, 20, 40)}
    (HERE / "eval_results.json").write_text(json.dumps(res, indent=1))
    for p, c in res["cards"].items():
        print(p, PRODUCTS[p][0], c["right"], c["n"],
              round(c["lo"], 3), "silent", c["silent"], "caught",
              c["caught"], {s: v["right"] for s, v in c["slices"].items()},
              res["demo"][p])
    print("claim99", {p: (round(v["lower"], 3), v["supported"])
                      for p, v in res["claim99"].items()},
          res["claim99"]["P1"]["n_needed_if_perfect"])
    print("claim95", {p: v["supported"] for p, v in res["claim95"].items()})
    print("pairs", res["pairs"])
    for k, v in res["stability"].items():
        print(k, [(x["size"], round(x["a_ahead"], 3), round(x["level"], 3),
                   round(x["b_ahead"], 3)) for x in v])
    print("hard", {p: (c["right"], c["n"], c["silent"], c["caught"],
                       round(c["lo"], 3))
                   for p, c in res["hard"].items()}, res["hard_pair"])
    print("by_kind", res["by_kind"])
    print("pilot seeds", res["pilot_seeds"])


if __name__ == "__main__":
    main()
