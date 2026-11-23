"""Can a model check EN 16931 rules? Twelve invoices, the 28 rule
statements from levy.indirect.einvoice.RULES, and the invoice as
JSON. The model lists the rule IDs broken; validate() is the gold.
Run from code/:  python -m chapters.ch27_indirect_agents.einvoice_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM
from levy.indirect.einvoice import RULES, validate
from chapters.ch27_indirect_agents.einvoice_fixtures import INVOICES

HERE = Path(__file__).parent
OUT = HERE / "einvoice_results.json"
SYS = ("You validate e-invoices against EN 16931 business rules. "
       "Amounts must match exactly to the cent. Reply with JSON "
       'only: {"broken": ["BR-..."]} (empty list if none).')


def run(verbose=True):
    llm = LLM(backend="xai", temperature=0.0, max_tokens=300)
    rules = "\n".join(f"{k}: {v}" for k, v in RULES.items())
    rows, tok = [], {"in": 0, "out": 0}
    for iid, inv, planted in INVOICES:
        gold = validate(inv)
        r = llm.complete(SYS, f"Rules:\n{rules}\n\nInvoice:\n"
                         + json.dumps(inv, ensure_ascii=False))
        tok["in"] += r.input_tokens
        tok["out"] += r.output_tokens
        try:
            got = json.loads(r.text[r.text.find("{"):
                                    r.text.rfind("}") + 1])["broken"]
        except Exception:
            got = ["?parse"]
        rows.append({"id": iid, "gold": gold, "model": sorted(got),
                     "exact": sorted(got) == sorted(gold),
                     "missed": sorted(set(gold) - set(got)),
                     "false": sorted(set(got) - set(gold))})
    summ = {"exact": sum(r["exact"] for r in rows),
            "invoices_with_miss": sum(bool(r["missed"]) for r in rows),
            "invoices_with_false": sum(bool(r["false"]) for r in rows),
            "clean_flagged": [r["id"] for r in rows
                              if not r["gold"] and r["model"]]}
    out = {"model": llm.model, "n": len(rows), "summary": summ,
           "tokens": tok, "rows": rows}
    OUT.write_text(json.dumps(out, indent=1))
    if verbose:
        for r in rows:
            print(f"  {r['id']} gold {r['gold']} model {r['model']}")
        print(summ, tok)
    return out


if __name__ == "__main__":
    run()
