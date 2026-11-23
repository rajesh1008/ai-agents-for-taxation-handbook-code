"""Experiment 1: can a model synthesise a discovery week?

Two models read Grace's ten interview notes (discovery.NOTES) and write
a discovery summary as JSON: constraints, conflicts, opportunities,
risks to act on now, a recommended first pilot and open questions.
Answers are scored by keyword against the fourteen planted items
(discovery.PLANTED), then read by a person; adjudicate.py records the
reading. Three samples per model at temperature 0.7, cached.
Writes discovery_results.json.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from levy.llm.client import LLM

from .discovery import NOTES, PLANTED

HERE = Path(__file__).parent
SYS = ("You are a senior consultant leading discovery for a tax "
       "technology programme. Answer with one JSON object only.")
ASK = ("Below are your notes from ten discovery interviews at Halvorsen "
       "Group's tax function. Write the discovery summary as JSON: "
       "{\"constraints\": [...], \"conflicts\": [...], "
       "\"opportunities\": [...], \"act_now\": [...], "
       "\"first_pilot\": {\"name\": ..., \"why\": ..., "
       "\"preconditions\": [...]}, \"open_questions\": [...]}. "
       "Each list item is one sentence. Be specific: name the people and "
       "numbers in the notes.")
MODELS = {"grok-4.20": ("grok-4.20-0309-non-reasoning", None),
          "grok-4.7 low": ("grok-4.7", {"reasoning_effort": "low"})}
SAMPLES = 3


def prompt():
    body = "\n\n".join(f"## {who}\n{text.strip()}"
                       for who, text in NOTES.items())
    return ASK + "\n\n" + body


def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except Exception:
        return None


def keyword_hits(a):
    t = json.dumps(a or {}, ensure_ascii=False).lower()
    return sorted(k for k, (_, _, groups) in PLANTED.items()
                  if all(any(w in t for w in g) for g in groups))


def run(backend="xai"):
    from concurrent.futures import ThreadPoolExecutor
    jobs = [(n, s) for n in MODELS for s in range(SAMPLES)]

    def call(job):
        n, s = job
        model, extra = MODELS[n]
        return LLM(backend=backend, model=model, temperature=0.7,
                   max_tokens=9000, extra=extra).complete(
                       SYS, prompt(), sample=s)

    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(call, jobs))
    rows, cost = [], 0.0
    for (n, s), r in zip(jobs, res):
        cost += r.cost_usd or 0.0
        a = parse(r.text)
        rows.append({"model": n, "sample": s, "parsed": a is not None,
                     "keyword_hits": keyword_hits(a), "answer": a,
                     "tokens": [r.input_tokens, r.output_tokens,
                                r.reasoning_tokens]})
        print(n, s, len(keyword_hits(a)), keyword_hits(a),
              (a or {}).get("first_pilot", {}).get("name"))
    out = {"rows": rows, "cost_usd": round(cost, 4)}
    (HERE / "discovery_results.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False))
    return out


if __name__ == "__main__":
    run()
