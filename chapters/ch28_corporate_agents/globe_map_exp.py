"""Can a model map P&L lines to GloBE adjustments? 24 lines of
Northbridge GmbH's FY 2026 accounts, two conditions: 'closed'
(category names only) and 'grounded' (the Directive 2022/2523
Art. 16(1) definitions, quoted). Gold: gmbh_accounts.GOLD. The
euro effect of each mapping is computed by levy.corporate.globe_map.
Run from code/:  python -m chapters.ch28_corporate_agents.globe_map_exp
"""
import json
from decimal import Decimal
from pathlib import Path

from levy.llm.client import LLM
from levy.corporate.globe_map import (CATEGORIES, globe_income,
                                      covered_taxes)
from chapters.ch28_corporate_agents.gmbh_accounts import (LINES, GOLD,
                                                          LOCAL_RATE)

HERE = Path(__file__).parent
OUT = HERE / "globe_map_results.json"
DEFS = """Definitions (Council Directive (EU) 2022/2523, Art. 16(1)):
'net taxes expense' means the net amount of: covered taxes accrued as
an expense and any current and deferred covered taxes included in the
income tax expense, including covered taxes on income that is excluded
from the qualifying income or loss computation; deferred tax assets
attributable to a loss for the fiscal year; qualified domestic top-up
taxes accrued as an expense; taxes arising pursuant to the rules of
this Directive; disqualified refundable imputation taxes.
'excluded dividend' means a dividend or other distribution received or
accrued in respect of an ownership interest, except one received in
respect of an ownership interest held by the group in an entity that
carries rights to less than 10% of the profits, capital or reserves,
or voting rights of that entity (a 'portfolio shareholding') and that
is economically owned by the constituent entity for less than one
year at the date of the distribution.
'excluded equity gain or loss' means a gain, profit or loss arising
from: changes in the fair value of an ownership interest, except for a
portfolio shareholding; profits or losses in respect of an ownership
interest included under the equity method of accounting; and gains
and losses from the disposal of an ownership interest, except for the
disposal of a portfolio shareholding.
'asymmetric foreign currency gain or loss' means a foreign currency
gain or loss of an entity whose accounting and tax functional
currencies are different (and attributable to those currencies).
'policy disallowed expense' means an expense accrued for illegal
payments, including bribes and kickbacks; and an expense accrued for
fines and penalties that equal or exceed EUR 50 000.
'prior period errors and changes in accounting principles' means a
change in the opening equity at the beginning of a fiscal year
attributable to the correction of an error in a previous year's
financial accounting net income or loss, or a change in accounting
principles or policy.
'accrued pension expense' means the difference between the pension
liability expense included in the financial accounting net income or
loss and the amount contributed to a pension fund for the fiscal year.
"""
SYS = ("You prepare Pillar Two (GloBE) data for a German constituent "
       "entity. Map each accounting line to exactly one category key. "
       'Reply with JSON only: {"category": "<key>", "reason": "..."}')


def run(verbose=True):
    llm = LLM(backend="xai", temperature=0.0, max_tokens=300)
    cats = "\n".join(f"{k}: {v}" for k, v in CATEGORIES.items())
    out, tok = {}, {"in": 0, "out": 0}
    for cond in ("closed", "grounded"):
        rows, mapping = [], {}
        for l in LINES:
            ctx = (DEFS + "\n") if cond == "grounded" else ""
            r = llm.complete(SYS, f"{ctx}Categories:\n{cats}\n\nLine: "
                             f"{l['desc']}; amount EUR {l['amount']}")
            tok["in"] += r.input_tokens
            tok["out"] += r.output_tokens
            try:
                j = json.loads(r.text[r.text.find("{"):
                                      r.text.rfind("}") + 1])
                cat, why = j["category"], j.get("reason", "")
            except Exception:
                cat, why = "?parse", r.text[:200]
            mapping[l["id"]] = cat if cat in CATEGORIES else "none"
            rows.append({"id": l["id"], "gold": GOLD[l["id"]],
                         "model": cat, "ok": cat == GOLD[l["id"]],
                         "reason": why})
        g = globe_income(LINES, mapping)
        ct = covered_taxes(LINES, mapping, Decimal(LOCAL_RATE))
        out[cond] = {"rows": rows, "right": sum(r["ok"] for r in rows),
                     "wrong": [r["id"] for r in rows if not r["ok"]],
                     "globe_income": str(g["globe"]),
                     "covered_taxes": str(ct)}
    g = globe_income(LINES, GOLD)
    out["gold"] = {"globe_income": str(g["globe"]),
                   "covered_taxes": str(covered_taxes(
                       LINES, GOLD, Decimal(LOCAL_RATE)))}
    out["tokens"], out["model"] = tok, llm.model
    OUT.write_text(json.dumps(out, indent=1))
    if verbose:
        for c in ("closed", "grounded"):
            print(c, out[c]["right"], out[c]["wrong"],
                  out[c]["globe_income"], out[c]["covered_taxes"])
            for r in out[c]["rows"]:
                if not r["ok"]:
                    print("   ", r["id"], r["gold"], "->", r["model"],
                          "|", r["reason"][:150])
        print("gold", out["gold"], tok)
    return out


if __name__ == "__main__":
    run()
