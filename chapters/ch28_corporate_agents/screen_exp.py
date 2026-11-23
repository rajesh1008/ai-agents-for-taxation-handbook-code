"""Can a model do the functional screen? For each of 24 candidates it
proposes one reason code from levy.corporate.tp_trail.REASONS with a
verbatim evidence quote from the description. Scored against GOLD
(the people's decisions, recorded first); quotes are checked with
quote_ok. The range is then built both ways. Run from code/:
    python -m chapters.ch28_corporate_agents.screen_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM
from levy.corporate.tp import india_range
from levy.corporate.tp_trail import (REASONS, quant_screens,
                                     weighted_pli, quote_ok)
from chapters.ch28_corporate_agents.comparables import CANDIDATES, GOLD

HERE = Path(__file__).parent
OUT = HERE / "screen_results.json"
SYS = ("You screen companies as transfer-pricing comparables for an "
       "Indian engineering and contract-manufacturing services "
       "provider that owns no products or intangibles. Choose exactly "
       "one code. Quote, word for word, the sentence or phrase from "
       "the description that supports it. Reply with JSON only: "
       '{"code": "...", "evidence": "..."}')


def _range(ids):
    vals = [weighted_pli(c.years) for c in CANDIDATES
            if c.cid in ids and all(quant_screens(c).values())]
    r = india_range(vals) if len(vals) >= 6 else None
    return len(vals), ({k: str(round(v * 100, 2)) for k, v in r.items()}
                       if r else None)


def run(verbose=True):
    llm = LLM(backend="xai", temperature=0.0, max_tokens=250)
    codes = "\n".join(f"{k}: {v}" for k, v in REASONS.items())
    rows, tok = [], {"in": 0, "out": 0}
    for c in CANDIDATES:
        r = llm.complete(SYS, f"Codes:\n{codes}\n\nCompany: {c.name}\n"
                         f"Description: {c.description}")
        tok["in"] += r.input_tokens
        tok["out"] += r.output_tokens
        try:
            j = json.loads(r.text[r.text.find("{"):r.text.rfind("}") + 1])
            code, ev = j["code"], j.get("evidence", "")
        except Exception:
            code, ev = "?parse", ""
        rows.append({"id": c.cid, "gold": GOLD[c.cid], "model": code,
                     "ok": code == GOLD[c.cid], "evidence": ev,
                     "quote_ok": quote_ok(ev, c.description)})
    model_acc = {r["id"] for r in rows if r["model"] == "ACCEPT"}
    gold_acc = {k for k, v in GOLD.items() if v == "ACCEPT"}
    out = {"rows": rows, "right": sum(r["ok"] for r in rows),
           "wrong": [r["id"] for r in rows if not r["ok"]],
           "quotes_ok": sum(r["quote_ok"] for r in rows),
           "range_gold": _range(gold_acc),
           "range_model": _range(model_acc),
           "tokens": tok, "model": llm.model}
    OUT.write_text(json.dumps(out, indent=1))
    if verbose:
        for r in rows:
            print(r["id"], r["gold"], r["model"], r["quote_ok"],
                  r["evidence"][:90])
        print({k: v for k, v in out.items() if k != "rows"})
    return out


if __name__ == "__main__":
    run()
