"""A deterministic rule for the thousands-space error (Chapter 58).

Experiment 1 found that every one of grok-4.20's 16 errors on 120
messy documents was the same: a figure printed as "5 315.97" read as
315.97. The rule flags a proposed figure that equals the tail of a
space-separated number on the document. Run on grok-4.20's cached
answers for the 120 messy documents of Experiment 1 and the 72 of
Chapter 56, it reports errors flagged and right answers flagged.
Cache-only: a cache miss raises. Writes space_rule_results.json.
Run: python3 -m chapters.ch58_human_review.space_rule
"""
import json
import re
from pathlib import Path

import levy.llm.client as C
from chapters.ch56_economics.docs import FIELDS, build
from chapters.ch56_economics.extract import (SYSTEM, prompt, read_json,
                                             schema)
from levy.llm.client import LLM

HERE = Path(__file__).parent
SPACED = re.compile(r"(?<![\d,.])(\d{1,3}) (\d{3}\.\d\d)(?![\d])")


def tails(text):
    return {float(m.group(2)) for m in SPACED.finditer(text)}


def flag(text, value):
    return value is not None and round(value, 2) in tails(text)


def _no_key():
    raise RuntimeError("cache miss: refusing to call the provider")


def run(docs):
    res = {"answers": 0, "wrong": 0, "wrong_flagged": 0,
           "right_flagged": 0}
    for d in docs:
        llm = LLM(backend="xai", model="grok-4.20-0309-non-reasoning",
                  temperature=0.0, max_tokens=300,
                  response_format=schema(d["kind"]))
        a = read_json(llm.complete(SYSTEM, prompt(d)).text) or {}
        for k, _ in FIELDS[d["kind"]]:
            v, want = a.get(k), d["truth"].get(k)
            if not isinstance(v, (int, float)):
                continue
            res["answers"] += 1
            wrong = want is None or abs(v - want) > .005
            f = flag(d["text"], v)
            res["wrong"] += wrong
            res["wrong_flagged"] += wrong and f
            res["right_flagged"] += (not wrong) and f
    return res


def main():
    C._load_xai_key = _no_key
    out = {"messy_120": run(build(seed=5801, n=40, messy_share=1.0)),
           "ch56_72": run(build())}
    (HERE / "space_rule_results.json").write_text(json.dumps(out,
                                                             indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
