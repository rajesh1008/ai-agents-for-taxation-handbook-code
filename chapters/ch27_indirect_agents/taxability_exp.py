"""Three ways to classify 36 food items for Indiana sales tax.

A closed:   the model answers TAXABLE/EXEMPT from its own knowledge.
B grounded: the model gets the statutory definitions (no Appendix A,
            which would leak the answers) and answers.
C facts:    the model reads the label into FoodFacts; the engine in
            levy.indirect.taxability decides; None facts -> REVIEW.

xAI, temperature 0, cached. Run from code/:
    python -m chapters.ch27_indirect_agents.taxability_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM
from levy.indirect.taxability import FIELDS, decide_in, facts_from_dict
from chapters.ch27_indirect_agents.gold_taxability import GOLD, HELDOUT

HERE = Path(__file__).parent
OUT = HERE / "taxability_results.json"

DEFS = """Indiana definitions (IC 6-2.5-5-20, IC 6-2.5-1-12, -26; DOR
Information Bulletin 29, Sept 2025):
- Food and food ingredients for human consumption are exempt. The
  exemption excludes candy, alcoholic beverages, soft drinks, food
  sold heated or heated by the seller, two or more ingredients mixed
  or combined by the seller for sale as a single item, food sold with
  eating utensils provided by the seller, tobacco, and dietary
  supplements.
- Even so, these are food if sold without seller-provided utensils:
  bakery items (bread, rolls, croissants, pastries, donuts, cakes,
  pies, muffins, cookies, etc.), and food sold unheated by weight or
  volume as a single item. A bakery item warmed by the merchant or
  sold straight from the oven is not prepared food unless the
  merchant provides utensils.
- Candy: preparations of sugar, honey or other natural or artificial
  sweeteners with chocolate, fruits, nuts or other ingredients or
  flavourings in the form of bars, drops or pieces. Not candy if it
  contains flour listed on the label or requires refrigeration.
- Soft drinks: non-alcoholic beverages with natural or artificial
  sweeteners; excludes beverages containing milk or milk products,
  soy, rice or similar milk substitutes, or more than 50% vegetable
  or fruit juice by volume. Powdered mixes are not liquid beverages.
- Dietary supplements (Supplement Facts label) are taxable.
- Items not ingested by humans (pet food, paper, soap) and
  over-the-counter drugs are not food and are taxable."""

SYS_ANS = ("You determine Indiana sales tax for items sold at a "
           "grocery or bakery counter. Reply with JSON only: "
           '{"status": "TAXABLE" or "EXEMPT", "reason": "..."}')
SYS_FACTS = ("You read product descriptions into facts. Reply with "
             "JSON only, one key per field, each true, false or "
             "null. Use null when the description does not settle "
             "the fact. Fields: " + ", ".join(FIELDS) + ".")
FIELD_HELP = """Field meanings: ingested_by_humans (food or drink for
people); otc_drug (Drug Facts panel); supplement_facts_label;
liquid_beverage (sold as a drinkable liquid); sweetened (contains
sugar, honey, syrup or another natural or artificial sweetener);
milk_or_substitute; juice_over_50pct; bars_drops_pieces (sold as
bars, drops or pieces); flour_on_label; requires_refrigeration
(must be kept cold or frozen); bakery_item (bread, rolls, pastries,
cakes, cookies, etc.); heated_by_seller; utensils_by_seller (seller
provides plates, forks, napkins, straws; packaging is not a plate);
mixed_by_seller (seller combined two or more ingredients);
sold_by_weight_unheated."""

# v2: written after the first run, from the dev-set errors only (the
# model read loose nuts, dried fruit, marshmallows and popcorn as not
# "pieces"). Scored on HELDOUT, which it never saw.
FIELD_HELP_V2 = FIELD_HELP.replace(
    "bars_drops_pieces (sold as\nbars, drops or pieces)",
    "bars_drops_pieces (true for any solid item\nsold as a bar or as "
    "separate small units, loose or wrapped, such as nuts,\ndried "
    "fruit, marshmallows or popcorn; false for liquids, powders,\n"
    "spreads, cremes and items eaten with a spoon)")


def _json(text):
    try:
        return json.loads(text[text.find("{"):text.rfind("}") + 1])
    except Exception:
        return {}


def _score(rows, cond):
    right = sum(r[cond] == r["gold"] for r in rows)
    review = sum(r[cond] == "REVIEW" for r in rows)
    return {"right": right, "review": review,
            "wrong": len(rows) - right - review,
            "wrong_ids": [r["id"] for r in rows
                          if r[cond] not in (r["gold"], "REVIEW")]}


CONDS = ("closed", "grounded", "facts_v1", "facts_v2")


def run(verbose=True):
    assert "separate small units" in FIELD_HELP_V2
    llm = LLM(backend="xai", temperature=0.0, max_tokens=400)
    tok = {"in": 0, "out": 0}
    out = {"model": llm.model, "sets": {}}
    for name, items in (("dev", GOLD), ("heldout", HELDOUT)):
        rows = []
        for tid, desc, gold, src in items:
            row = {"id": tid, "gold": gold}
            calls = {
                "closed": (SYS_ANS, f"Item: {desc}"),
                "grounded": (SYS_ANS, f"{DEFS}\n\nItem: {desc}"),
                "facts_v1": (SYS_FACTS, f"{FIELD_HELP}\n\nItem: {desc}"),
                "facts_v2": (SYS_FACTS,
                             f"{FIELD_HELP_V2}\n\nItem: {desc}"),
            }
            for cond, (sys_, prompt) in calls.items():
                r = llm.complete(sys_, prompt)
                tok["in"] += r.input_tokens
                tok["out"] += r.output_tokens
                j = _json(r.text)
                if cond.startswith("facts"):
                    d = decide_in(facts_from_dict(j))
                    row[cond] = d.status
                    row[cond + "_needs"] = list(d.needs)
                    row[cond + "_json"] = j
                else:
                    row[cond] = str(j.get("status", "?")).upper()
                    row[cond + "_reason"] = j.get("reason", "")[:300]
            rows.append(row)
        out["sets"][name] = {
            "n": len(rows),
            "summary": {c: _score(rows, c) for c in CONDS},
            "rows": rows}
    out["tokens"] = tok
    OUT.write_text(json.dumps(out, indent=1))
    if verbose:
        for name, s in out["sets"].items():
            print(f"== {name} (n={s['n']})")
            for c, v in s["summary"].items():
                print(f"  {c:<9} right {v['right']:>2}  wrong "
                      f"{v['wrong']:>2}  review {v['review']:>2}  "
                      f"{v['wrong_ids']}")
        print("tokens", tok)
    return out


if __name__ == "__main__":
    run()
