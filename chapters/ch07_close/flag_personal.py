"""Ask a small model which payees in a restaurant's bank feed might be personal.

The model sees payee names, counts and totals only (no account numbers, no
owner identifiers beyond what is in the payee text). Its output is a list of
questions for the owner, never a reclassification.

Run from code/:  python -m chapters.ch07_close.flag_personal [--backend replay]
"""
import argparse, csv, json, re
from collections import defaultdict
from pathlib import Path

from levy.core.money import D
from levy.llm.client import LLM

HERE = Path(__file__).parent
SYSTEM = ("You help an accountant clean up a small restaurant's books. Given payees from its business "
          "bank account, list the payees whose transactions might be personal rather than business "
          "and say why in under 15 words. Answer only JSON: [{\"payee\": ..., \"why\": ...}]. "
          "Do not decide; these become questions for the owner.")


def main(backend="xai"):
    agg = defaultdict(lambda: [0, D(0)])
    with open(HERE / "bank.csv") as f:
        for r in csv.DictReader(f):
            agg[r["text"]][0] += 1
            agg[r["text"]][1] += D(r["amount"])
    lines = "\n".join(f"{p} | {n} txns | total {t}" for p, (n, t) in sorted(agg.items()))
    res = LLM(backend=backend).complete(SYSTEM, "Business: taqueria, Fort Wayne, Indiana.\n" + lines)
    flags = json.loads(re.search(r"\[.*\]", res.text, re.S).group(0))
    for x in flags:
        print(f"  {x['payee']:<32} {x['why']}")
    print(f"tokens in {res.input_tokens}, out {res.output_tokens}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="xai")
    main(ap.parse_args().backend)
