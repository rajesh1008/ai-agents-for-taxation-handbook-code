"""Experiment 4: from a summary of last year's return, which documents will the Carters
need? Model list against the code's expected_documents (14 items). Three samples at 0.7.
Matches are hand-labelled in organiser_review.py. Cached.

Run from code/:  python -m chapters.ch32_household_agents.organiser_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM

HERE = Path(__file__).resolve().parent
SUMMARY = (
    "Emily and James Carter, married filing jointly, 2025 return. Wages from Corwin "
    "Pharmaceuticals (Emily) and Tessellate Software (James, including vested RSUs). "
    "Interest and dividends. Sales of RSU shares through Fidelis Brokerage and of bitcoin "
    "through Keystone Exchange. A rental duplex at 418 Maple Row, Noblesville. Mortgage on "
    "their home. Daycare for their youngest. A 529 plan distribution for college. A heat "
    "pump installed in 2025, claimed for the energy credit. Three children, 17, 14 and 9."
)
SYSTEM = ("You help a household get ready for next year's tax return. From the summary of "
          "last year's return, list every document or record they should collect for 2026, "
          "one per line, each with who provides it. No other text.")


def run(samples=3):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=700)
    rows, tin, tout = [], 0, 0
    for s in range(samples):
        r = llm.complete(SYSTEM, SUMMARY, sample=s)
        tin += r.input_tokens or 0
        tout += r.output_tokens or 0
        items = [x.strip(" -*0123456789.") for x in r.text.splitlines() if x.strip()]
        rows.append({"sample": s, "items": items})
    out = {"model": llm.model, "tokens": {"in": tin, "out": tout}, "rows": rows}
    (HERE / "organiser_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    res = run()
    for r in res["rows"]:
        print("== sample", r["sample"])
        for i, x in enumerate(r["items"]):
            print(f"  {i:2d} {x}")
    print(res["tokens"])
