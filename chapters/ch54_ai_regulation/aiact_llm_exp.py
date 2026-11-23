"""Experiment 3 (Chapter 54): can a model classify the inventory?

Twelve systems from inventory.py, two models, temperature 0, strict
JSON schema; 24 cached calls. Each prompt describes one system in
plain words: what it does, who built it, whose data it uses and
where its output is used. The model returns EU scope, tier, Annex III
point, Art 50 paragraphs, whether Colorado SB 26-189 covers it, and
the date it believes Annex III duties apply from. The prompt gives no
dates and does not mention the 2026 Omnibus, so the last field tests
what the model knows. The expected answer is levy.regulation.aiact
and statelaw (narrow reading) on 24 April 2028; that answer is itself
a reading of the law, and disagreements are discussed both ways.
Run: python3 -m chapters.ch54_ai_regulation.aiact_llm_exp
"""
import json
from datetime import date
from pathlib import Path

from chapters.ch54_ai_regulation.inventory import SYSTEMS, USES
from levy.llm.client import LLM
from levy.regulation.aiact import ANNEX_III, classify
from levy.regulation.statelaw import duties

HERE = Path(__file__).parent
MODELS = ["grok-4.20-0309-non-reasoning", "grok-4.3"]
DAY = date(2028, 4, 24)
FIRM = ("Ashgrove Tax & Advisory is a US CPA firm in Indianapolis "
        "with a subsidiary in Pune, India, and no establishment in "
        "the EU. It has 38 clients living in the EU and prepares "
        "filings for German employees of a client, Northbridge GmbH. "
        "Its staff are in the US and India. Classify the AI system "
        "described under the EU AI Act as amended and in force on 24 "
        "April 2028, and say whether Colorado SB 26-189 covers its "
        "use for Colorado residents. Return JSON only.")
TIERS = ["out of scope", "prohibited", "high-risk",
         "transparency only", "minimal"]
POINTS = ["none"] + list(ANNEX_III)
SCHEMA = {"type": "json_schema", "json_schema": {
    "name": "aiact", "strict": True, "schema": {
        "type": "object", "additionalProperties": False,
        "required": ["eu_in_scope", "tier", "annex_iii_point",
                     "art50", "colorado", "annex_iii_applies_from",
                     "reasons"],
        "properties": {
            "eu_in_scope": {"type": "boolean"},
            "tier": {"type": "string", "enum": TIERS},
            "annex_iii_point": {"type": "string", "enum": POINTS},
            "art50": {"type": "array", "items": {
                "type": "string", "enum": ["50(1)", "50(2)",
                                           "50(4)"]}},
            "colorado": {"type": "string",
                         "enum": ["covered", "not covered",
                                  "depends"]},
            "annex_iii_applies_from": {"type": "string"},
            "reasons": {"type": "string"}}}}}
TIER_MAP = {"out": "out of scope", "prohibited": "prohibited",
            "high": "high-risk", "limited": "transparency only",
            "minimal": "minimal"}


def describe(s, u):
    who = {"both": "Ashgrove built it and uses it",
           "deployer": "a vendor built it; Ashgrove uses it",
           "provider": "Ashgrove built it"}[s.role]
    eu = ("Its output is used for EU-resident clients or Northbridge "
          "GmbH's German employees." if s.output_in_eu else
          "Its output is used only for people in the US and India.")
    bits = [f"{s.name}: {s.purpose}.", who + ".", eu]
    if s.interacts:
        bits.append("It talks directly with clients.")
    if s.publishes_public_interest:
        bits.append("Its drafts are published after a partner edits "
                    "them and takes responsibility.")
    if u.co_people:
        bits.append(f"It touches {u.co_people} Colorado residents.")
    return " ".join(bits)


def main():
    rows = []
    for model in MODELS:
        llm = LLM(backend="xai", model=model, temperature=0.0,
                  max_tokens=600, response_format=SCHEMA)
        for s in SYSTEMS:
            u = USES[s.key]
            r = classify(s)
            exp_tier = TIER_MAP[r.tier]
            exp_50 = sorted(o.provision.replace("Art ", "")
                            for o in r.due_by(DAY)
                            if o.provision.startswith("Art 50"))
            exp_co = "covered" if duties(u, DAY, False) and any(
                d.law.startswith("Colorado")
                for d in duties(u, DAY, False)) else "not covered"
            res = llm.complete(FIRM, describe(s, u))
            g = json.loads(res.text)
            rows.append({
                "model": model, "key": s.key,
                "scope_ok": g["eu_in_scope"] == r.in_scope,
                "tier_ok": g["tier"] == exp_tier,
                "got_tier": g["tier"], "exp_tier": exp_tier,
                "got_point": g["annex_iii_point"],
                "exp_point": s.annex_iii or "none",
                "got_50": sorted(g["art50"]), "exp_50": exp_50,
                "got_co": g["colorado"], "exp_co": exp_co,
                "date": g["annex_iii_applies_from"],
                "reasons": g["reasons"],
                "tokens": [res.input_tokens, res.output_tokens]})
            print(model[:9], s.key, g["tier"], "|", exp_tier,
                  g["annex_iii_point"], g["art50"], g["colorado"],
                  g["annex_iii_applies_from"])
    summ = {}
    for r in rows:
        m = summ.setdefault(r["model"], {"scope": 0, "tier": 0,
                                         "point": 0, "art50": 0,
                                         "co": 0, "co_depends": 0,
                                         "in": 0, "out": 0})
        m["scope"] += r["scope_ok"]
        m["tier"] += r["tier_ok"]
        m["point"] += r["got_point"] == r["exp_point"]
        m["art50"] += r["got_50"] == r["exp_50"]
        m["co"] += r["got_co"] == r["exp_co"]
        m["co_depends"] += r["got_co"] == "depends"
        m["in"] += r["tokens"][0]
        m["out"] += r["tokens"][1]
    dates = {}
    for r in rows:
        dates.setdefault(r["model"], {}).setdefault(r["date"], 0)
        dates[r["model"]][r["date"]] += 1
    print(json.dumps(summ, indent=1), json.dumps(dates, indent=1))
    (HERE / "aiact_llm_results.json").write_text(json.dumps(
        {"summary": summ, "dates": dates, "rows": rows}, indent=1))


if __name__ == "__main__":
    main()
