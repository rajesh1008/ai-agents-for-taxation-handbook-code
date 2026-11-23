"""Lab 57: the redirect drill (Chapter 57).

Scenario: at 12:00 on a working day the provider retires the slug
Ashgrove pins for extraction, notes, reviews and letters, and redirects
it to grok-4.3, as its May 2026 notice did for older slugs: a
non-reasoning slug goes to effort 'none', a reasoning slug to 'low'.
Both cases are costed. Nothing errors. The day's calls are Chapter 56's
simulated peak day (1,676 calls). Per-call cost and latency after the
redirect come from Experiment 3's measured grok-4.3 arms.
Step 1: count what changes with no response check, over the day and
        over a 22-day month (the invoice is the first signal).
Step 2: with check_response(), find the first flagged response.
Step 3: re-validate the candidate replacements per task on the gold
        sets: grok-4.3 'none' for extraction (Experiment 3) and for
        letters (24 new calls here, cached).
Step 4: probe an alias: one call to grok-4.20-non-reasoning-latest,
        and record the model the provider reports (cached).
Writes lab57_results.json.
Run: python3 -m chapters.ch57_model_strategy.lab57
"""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from chapters.ch56_economics import budget_exp as B
from chapters.ch56_economics.docs import build
from chapters.ch56_economics.stage_exp import LETTER_SYS, facts
from chapters.ch57_model_strategy import change_exp as E
from levy.gateway.policy import check_response
from levy.gateway.revalidate import compare
from levy.llm.client import LLM

HERE = Path(__file__).parent
G420, G43 = "grok-4.20-0309-non-reasoning", "grok-4.3"
NOON = 12 * 3600


def letters_g43(docs):
    by_h = defaultdict(list)
    for d in docs:
        by_h[d["household"]].append(d)
    rows = []
    for h, hd in sorted(by_h.items()):
        r = E.call(G43, {"reasoning_effort": "none"}, False, LETTER_SYS,
                   f"Client household {h}\nTax year: 2025\n"
                   f"Documents received:\n{facts(hd)}", max_tokens=2000)
        years = set(re.findall(r"\b20\d\d\b", r.text))
        inc = [d for d in hd if d.get("incomplete")]
        asks = True
        if inc:
            word = "withh" if inc[0]["kind"] == "W-2" else "qualified"
            asks = word in r.text.lower()
        rows.append({"right": years == {"2025"} and asks, "r": r})
    return rows


def main():
    res = json.loads((HERE / "change_results.json").read_text())
    ex = res["extraction"]
    inc, low = ex["grok-4.20 (incumbent)"], ex["grok-4.3 low"]
    none = ex["grok-4.3 none"]
    ratio = low["usd"] / inc["usd"]
    ev, _ = B.events()
    normal = [e for e in ev if not (e[2] == "review" and e[0] >= B.BUG
                                    and e[3] > 2000)]
    after = [e for e in normal if e[0] >= NOON]
    by_stage = Counter(e[2] for e in after)
    units = len({e[1] for e in after})
    out = {"day_calls": len(normal), "redirected_calls": len(after),
           "redirected_by_stage": dict(by_stage),
           "returns_touched_day": units,
           "returns_touched_month": units * 22,
           "unapproved_calls": sum(n for st, n in by_stage.items()
                                   if st != "extract"),
           "cost_ratio_low_vs_incumbent": ratio,
           "cost_ratio_none_vs_incumbent": none["usd"] / inc["usd"],
           "p50_s": {"incumbent": inc["p50_s"], "low": low["p50_s"],
                     "none": none["p50_s"]}}
    first = None
    for t, u, st, p, o in sorted(after):
        if check_response(G420, G43):
            first = (t, u, st)
            break
    out["first_flag"] = {"time": "%02d:%02d:%02d" % (
        first[0] // 3600, first[0] % 3600 // 60, first[0] % 60),
        "unit": first[1], "stage": first[2]}
    docs = build()
    lt_inc = E.letters(docs)["grok-4.20 (incumbent)"]
    lt_43 = letters_g43(docs)
    out["letters_g43_none"] = E.stats(lt_43)
    out["letters_gate"] = E.gate(lt_43, lt_inc)
    out["extraction_gate_g43_none"] = ex["grok-4.3 none"]["gate"]
    out["extraction_g43_none"] = {k: ex["grok-4.3 none"][k]
                                  for k in ("right", "silent", "usd",
                                            "p95_s")}
    llm = LLM(backend="xai", model="grok-4.20-non-reasoning-latest",
              temperature=0.0, max_tokens=5)
    r = llm.complete("Reply with one word.", "Say ok.")
    out["alias_probe"] = {"requested": "grok-4.20-non-reasoning-latest",
                          "reported": r.model}
    (HERE / "lab57_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items()
                      if k != "letters_gate"}, indent=1))
    print(out["letters_gate"]["gates"])


if __name__ == "__main__":
    main()
