"""Categorising Lakeview's 2026 bank feed (579 lines) five ways.

  rules            payee rules learned from 2025
  rules_guard      the same, asking when an amount is over 2x the payee's 2025 largest
  rules_guard_sim  plus character n-gram nearest neighbours for unknown payees
  model_only       xAI grok-4.20-0309-non-reasoning on every line (batches of 25), ASK allowed
  cascade          rules_guard -> similar -> model on what is left -> person

    python -m chapters.ch24_bookkeeping_agents.categorise_exp
"""
import csv
import json
import os
import re
from pathlib import Path

from levy.bookkeeping.categorise import ASK, Label, PayeeRules, Similar, cascade, score
from levy.llm.client import LLM

HERE = Path(__file__).parent
COA = {r["code"]: r["name"] for r in csv.DictReader(open(HERE.parent / "ch06_books" / "coa.csv"))}
COA["6145"] = "Bank charges"
SYS = ("You categorise bank transactions for Lakeview Bakery LLC, an S corporation bakery in Carmel, Indiana, "
       "owned by Maya Torres. Reply with JSON only.")


def prompt(batch):
    coa = "\n".join(f"{k} {v}" for k, v in COA.items())
    lines = "\n".join(f'{t["id"]} | {t["date"]} | {t["amount"]} | {t["text"]}' for t in batch)
    return (f"Chart of accounts:\n{coa}\n\nBank lines (id | date | amount, negative is money out | descriptor):\n"
            f"{lines}\n\nFor each line give the account code to post the other side of the bank entry to. "
            "Square and Shopify payouts clear 1050. Transfers to payroll checking go to 1010. If one payment must be "
            "split across accounts, answer SPLIT:code/code. Answer ASK when the descriptor cannot tell business from "
            "personal, or expense from asset, or the amount looks unusual for the payee. "
            'Return a JSON list of {"id": ..., "account": ..., "reason": short}.')


def parse(text):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        m = re.search(r"\[.*\]", t, re.S)
        return json.loads(m.group(0)) if m else []


def model_labels(txns, llm):
    out = {}
    for i in range(0, len(txns), 25):
        batch = txns[i:i + 25]
        got = parse(llm.complete(SYS, prompt(batch)).text)
        if isinstance(got, dict):
            lists = [v for v in got.values() if isinstance(v, list)]
            got = lists[0] if lists else [dict(v, id=k) for k, v in got.items() if isinstance(v, dict)]
        for r in got:
            if not isinstance(r, dict):
                continue
            a = str(r.get("account", "")).strip().upper()
            a = a if (a in COA or a == ASK or a.startswith("SPLIT:")) else ASK
            out[r.get("id")] = Label(r.get("id"), a, "model", r.get("reason", ""))
    return out


def main():
    H = list(csv.DictReader(open(HERE / "history_2025.csv")))
    F = list(csv.DictReader(open(HERE / "bank_2026.csv")))
    gold = {r["id"]: r["gold"] for r in F}
    llm = LLM(backend=os.environ.get("LEVY_BACKEND", "xai"), temperature=0.0, max_tokens=2500)
    plain = PayeeRules.learn(H)
    guard = PayeeRules.learn(H, amount_guard=2.0)
    sim = Similar(H)
    fill = lambda labs: [l or Label(t["id"], ASK, "person", "") for t, l in zip(F, labs)]
    results = {
        "rules": fill([plain.label(t) for t in F]),
        "rules_guard": fill([guard.label(t) for t in F]),
        "rules_guard_sim": cascade(F, guard, sim, {}),
    }
    every = model_labels(F, llm)
    results["model_only"] = [every.get(t["id"]) or Label(t["id"], ASK, "model", "missing") for t in F]
    left = [t for t, l in zip(F, results["rules_guard_sim"]) if l.stage == "person"]
    results["cascade"] = cascade(F, guard, sim, model_labels(left, llm))
    summary = {k: score(v, gold) for k, v in results.items()}
    errors = {k: [dict(id=l.txn_id, text=next(t["text"] for t in F if t["id"] == l.txn_id),
                       amount=next(t["amount"] for t in F if t["id"] == l.txn_id), got=l.account,
                       gold=gold[l.txn_id], stage=l.stage, reason=l.reason)
                  for l in v if l.account != ASK and l.account != gold[l.txn_id]] for k, v in results.items()}
    (HERE / "categorise_results.json").write_text(json.dumps(dict(
        model="grok-4.20-0309-non-reasoning", n=len(F), summary=summary, errors=errors), indent=1))
    for k, v in summary.items():
        print(k, v)
    for k in ("model_only", "cascade"):
        print("--", k)
        for e in errors[k]:
            print("  ", e["text"], e["amount"], "got", e["got"], "gold", e["gold"], "|", e["reason"][:80])


if __name__ == "__main__":
    main()
