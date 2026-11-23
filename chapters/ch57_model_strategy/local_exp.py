"""Experiment 2: small local models for a private step (Chapter 57).

The 72 documents of Chapter 56's Experiment 2, read by three small
models running on the box's CPU through Ollama (8 cores, no GPU), with
the same system prompt, the same strict JSON schema (Ollama's 'format')
and the same independent check and scoring. Nothing leaves the machine.
Compared with grok-4.20 from Chapter 56 (cached results).
Models: llama3.2-1b (1.2B, Q4_K_M), qwen2.5:3b-instruct (3.1B, Q4_K_M),
qwen2.5:7b-instruct (7.6B, Q4_K_M).
Cached; rerun replays. Writes local_results.json.
Run: python3 -m chapters.ch57_model_strategy.local_exp
"""
import json
import statistics as st
from pathlib import Path

from chapters.ch56_economics.docs import build
from chapters.ch56_economics.extract import (SYSTEM, check, correct, parse,
                                             prompt, read_json, schema)
from levy.llm.client import LLM

HERE = Path(__file__).parent
LOCAL = ["llama3.2-1b:latest", "qwen2.5:3b-instruct", "qwen2.5:7b-instruct"]


def run(model, docs, backend="ollama"):
    rows = []
    for d in docs:
        llm = LLM(backend=backend, model=model, temperature=0.0,
                  max_tokens=300, response_format=schema(d["kind"]))
        r = llm.complete(SYSTEM, prompt(d))
        ans = read_json(r.text)
        rows.append({"ok": check(d["kind"], ans), "right": correct(d, ans),
                     "latency": r.latency_s, "valid_json": ans is not None,
                     "messy": d["messy"]})
    return rows


def summary(rows, docs):
    lat = sorted(x["latency"] for x in rows)
    casc_right = casc_silent = casc_person = casc_model = 0
    for x, d in zip(rows, docs):
        p = parse(d["text"])
        if p is not None and check(d["kind"], p):
            casc_right += correct(d, p)
            continue
        if x["ok"]:
            casc_model += 1
            casc_right += x["right"]
            casc_silent += not x["right"]
        else:
            casc_person += 1
    return {"right": sum(x["right"] for x in rows),
            "passed_check": sum(x["ok"] for x in rows),
            "silent": sum(x["ok"] and not x["right"] for x in rows),
            "valid_json": sum(x["valid_json"] for x in rows),
            "right_messy": sum(x["right"] for x in rows if x["messy"]),
            "median_s": st.median(lat), "p95_s": lat[int(.95 * len(lat))],
            "total_s": sum(lat),
            "cascade": {"by_model": casc_model, "to_person": casc_person,
                        "right": casc_right, "silent": casc_silent}}


def main():
    docs = build()
    out = {"docs": len(docs), "messy": sum(d["messy"] for d in docs)}
    for m in LOCAL:
        out[m] = summary(run(m, docs), docs)
        print(m, out[m], flush=True)
    g = run("grok-4.20-0309-non-reasoning", docs, backend="xai")
    out["grok-4.20-0309-non-reasoning"] = summary(g, docs)
    (HERE / "local_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
