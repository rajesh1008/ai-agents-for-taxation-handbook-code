"""Draft the local-file paragraph on the comparables search from the
decision trail, five samples at temperature 0.7, checked with
levy.corporate.tp_draft.check. Run from code/:
    python -m chapters.ch28_corporate_agents.localfile_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM
from levy.corporate.tp import india_range
from levy.corporate.tp_draft import check, check_v2
from levy.corporate.tp_trail import quant_screens, weighted_pli
from chapters.ch28_corporate_agents.comparables import (CANDIDATES,
                                                        GOLD,
                                                        TESTED_NCP)

HERE = Path(__file__).parent
OUT = HERE / "localfile_results.json"


def facts():
    q_rej = {c.cid: [k for k, v in quant_screens(c).items() if not v]
             for c in CANDIDATES}
    acc = [c for c in CANDIDATES if not q_rej[c.cid]
           and GOLD[c.cid] == "ACCEPT"]
    rng = india_range([weighted_pli(c.years) for c in acc])
    r2 = {k: float(round(v * 100, 2)) for k, v in rng.items()}
    f_rej = sum(1 for c in CANDIDATES if not q_rej[c.cid]
                and GOLD[c.cid] != "ACCEPT")
    q_n = sum(1 for v in q_rej.values() if v)
    tested = float(round(TESTED_NCP * 100, 1))
    return {"candidates": len(CANDIDATES), "quant_rejected": q_n,
            "functional_rejected": f_rej, "final": len(acc),
            "accepted": [c.name for c in acc],
            "pli": "operating profit / operating cost (net cost plus)",
            "years": "FY 2023-24 to FY 2025-26, weighted under rule 81",
            "range_low_pct": r2["low"], "median_pct": r2["median"],
            "range_high_pct": r2["high"],
            "tested_forecast_pct": tested,
            "tested_in_range": r2["low"] <= tested <= r2["high"],
            "method": "transactional net margin method (TNMM)",
            "legal_basis": "rule 81 of the Income-tax Rules, 2026, "
                           "under section 165 of the Income-tax Act, "
                           "2025; range from the 35th to the 65th "
                           "percentile; median if outside",
            "numbers": [len(CANDIDATES), q_n, f_rej, len(acc),
                        r2["low"], r2["median"], r2["high"], tested]}


SYS = ("You draft sections of an Indian transfer-pricing local file "
       "(documentation under the Income-tax Act). Use only the facts "
       "given. Write one paragraph of 120 to 180 words.")


V1_HIDE = ("numbers", "method", "legal_basis")


def run(verbose=True):
    f = facts()
    llm = LLM(backend="xai", temperature=0.7, max_tokens=400)
    out, tok = {"facts": f}, {"in": 0, "out": 0}
    for ver, hide in (("v1", V1_HIDE), ("v2", ("numbers",))):
        shown = {k: v for k, v in f.items() if k not in hide}
        rows = []
        for s in range(5):
            r = llm.complete(SYS, "Facts:\n" + json.dumps(shown) +
                             "\nDraft the paragraph describing the "
                             "comparables search and its result.",
                             sample=s)
            tok["in"] += r.input_tokens
            tok["out"] += r.output_tokens
            rows.append({"sample": s, "draft": r.text,
                         "issues_v1": check(r.text, f),
                         "issues_v2": check_v2(r.text, f)})
        out[ver] = {"rows": rows,
                    "passed_check_v1": sum(not r["issues_v1"]
                                           for r in rows),
                    "passed_check_v2": sum(not r["issues_v2"]
                                           for r in rows)}
    out["tokens"], out["model"] = tok, llm.model
    OUT.write_text(json.dumps(out, indent=1))
    if verbose:
        for ver in ("v1", "v2"):
            print(ver, out[ver]["passed_check_v1"],
                  out[ver]["passed_check_v2"])
            for r in out[ver]["rows"]:
                print("  ", r["sample"], r["issues_v2"])
        print(tok)
        print(out["v2"]["rows"][0]["draft"])
    return out


if __name__ == "__main__":
    run()
