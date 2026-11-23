"""Ask a small model to propose COA -> Form 1120-S line mappings, then score it
against the reviewer-approved mapping. The model proposes; a person approves.

Run from code/:  python -m chapters.ch06_books.propose_mapping [--backend replay]
"""
import argparse
import csv
import json
import re
from pathlib import Path

from levy.ledger.taxmap import F1120S_LINES
from levy.llm.client import LLM

HERE = Path(__file__).parent
SYSTEM = ("You map a small business chart of accounts to US Form 1120-S (2025) lines. "
          "Answer only with JSON: {\"<account code>\": \"<line key>\"}. Use only the line keys given. "
          "Use BS for balance-sheet accounts. If you are unsure, use \"?\".")


def prompt():
    lines = "\n".join(f"{k}: {v}" for k, v in F1120S_LINES.items())
    with open(HERE / "coa.csv") as f:
        accts = "\n".join(f"{r['code']} {r['name']} ({r['type']})" for r in csv.DictReader(f))
    return f"Line keys:\n{lines}\n\nAccounts:\n{accts}\n"


def main(backend="xai"):
    try:
        res = LLM(backend=backend).complete(SYSTEM, prompt())
    except KeyError:
        # The recorded run predates a later correction to the line labels
        # in levy.ledger.taxmap, so its prompt no longer hashes to the cached
        # entry. Replay therefore scores the recorded proposal itself.
        print("replay: scoring the recorded proposal (proposed_mapping.json)")
        proposed = json.loads((HERE / "proposed_mapping.json").read_text())
        score(proposed)
        return
    m = re.search(r"\{.*\}", res.text, re.S)
    proposed = json.loads(m.group(0))
    score(proposed)
    # proposed_mapping.json is the run the book reports; other backends
    # write beside it instead of over it.
    name = ("proposed_mapping.json" if backend in ("anthropic", "replay")
            else f"proposed_mapping_{backend}.json")
    (HERE / name).write_text(json.dumps(proposed, indent=1))


def score(proposed):
    with open(HERE / "mapping.csv") as f:
        gold = {r["account"]: r["line"] for r in csv.DictReader(f)}
    agree = [a for a in gold if proposed.get(a) == gold[a]]
    unsure = [a for a in gold if proposed.get(a) == "?"]
    wrong = [(a, proposed.get(a), gold[a]) for a in gold if a not in agree and a not in unsure]
    print(f"agree {len(agree)}/{len(gold)}  unsure {len(unsure)}  disagree {len(wrong)}")
    for a, p, g in wrong:
        print(f"  {a}: model {p!r}  reviewer {g!r}")
    print("unsure:", unsure)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="xai")
    main(ap.parse_args().backend)
