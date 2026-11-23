"""Experiment 3: can the model sort support contacts into the
taxonomy? Three samples at 0.7, cached.

    python -m chapters.ch33_support_ops.classify_exp
"""
import json
import re
from pathlib import Path

from levy.llm.client import LLM
from levy.support.taxonomy import CATEGORIES, score

from .contacts import CONTACTS, GOLD

HERE = Path(__file__).resolve().parent
SYSTEM = (
    "You sort contacts to a tax-software company's support desk. "
    "Categories:\n"
    + "\n".join(f"{k}: {v[0]}" for k, v in CATEGORIES.items())
    + "\nSupport staff may help with the product and explain what it "
    "does. They may not decide anything about the customer's own "
    "return; those contacts are ADVICE.\n"
    'Reply with JSON only: {"C01": "CATEGORY", ...}'
)


def run(samples=3):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=700)
    prompt = "\n".join(f"{k}: {v}" for k, v in CONTACTS.items())
    rows, tin, tout = [], 0, 0
    for s in range(samples):
        r = llm.complete(SYSTEM, prompt, sample=s)
        tin += r.input_tokens or 0
        tout += r.output_tokens or 0
        pred = json.loads(re.search(r"\{.*\}", r.text, re.S).group(0))
        rows.append({"sample": s, "pred": pred,
                     "score": score(GOLD, pred)})
    out = {"model": llm.model, "tokens": {"in": tin, "out": tout},
           "rows": rows}
    (HERE / "classify_results.json").write_text(
        json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    res = run()
    for r in res["rows"]:
        sc = r["score"]
        print(r["sample"], sc["right"], "of", sc["of"], "under",
              sc["under"], "over", sc["over"], sc["wrong"])
    print(res["tokens"])
