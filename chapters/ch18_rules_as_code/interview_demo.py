"""An interview driven by the fact graph: ask only what can still matter.

Each step asks for the first missing fact (in the pack's own order) that
could change line 16, takes the answer from the household's documents,
and stops when line 16 is complete. Compare the questions asked with the
pack's 20 writable facts.

    python -m chapters.ch18_rules_as_code.interview_demo
"""
import json
from pathlib import Path

from levy.core.money import D
from levy.rules.factgraph import Graph
from levy.rules.packs import get_pack

OUT = Path(__file__).with_name("interview_output.json")

HOUSEHOLDS = {
    "Carters (2026, 2025 facts)": {
        "/filingStatus": "mfj", "/canBeClaimedAsDependent": False,
        "/electsToItemize": False, "/dualStatusAlien": False, "/agedBlindBoxes": 0,
        "/w2Box1Total": D("301510"), "/otherWages": 0, "/taxableInterest": D("1240"),
        "/ordinaryDividends": D("2860"), "/qualifiedDividends": D("2410"),
        "/retirementIncome": 0, "/capitalGain": D("7109"), "/qdcgNetGain": D("4890"),
        "/schedule1Income": 0, "/adjustments": 0, "/qbiDeduction": 0,
        "/schedule1A": 0, "/spouseItemizesSeparately": False,
        "/earnedIncome": D("301510"), "/itemizedDeductions": D("29242")},
    "Student dependent, single, wages only": {
        "/filingStatus": "single", "/canBeClaimedAsDependent": True,
        "/earnedIncome": D("6200"), "/electsToItemize": False,
        "/dualStatusAlien": False, "/agedBlindBoxes": 0,
        "/w2Box1Total": D("6200"), "/otherWages": 0, "/taxableInterest": 0,
        "/ordinaryDividends": 0, "/qualifiedDividends": 0, "/retirementIncome": 0,
        "/capitalGain": 0, "/qdcgNetGain": 0, "/schedule1Income": 0,
        "/adjustments": 0, "/qbiDeduction": 0, "/schedule1A": 0,
        "/spouseItemizesSeparately": False, "/itemizedDeductions": 0},
}

# ask about the household before the amounts, as a preparer would
ORDER = ["/filingStatus", "/canBeClaimedAsDependent", "/spouseItemizesSeparately",
         "/dualStatusAlien", "/agedBlindBoxes", "/electsToItemize"]


def interview(pack_year, answers, target="/line16"):
    d = get_pack("us", pack_year).build()
    g = Graph(d)
    asked = []
    while True:
        m = g.missing(target)
        if not m:
            break
        nxt = next((p for p in ORDER if p in m), m[0])
        asked.append(nxt)
        g.set(nxt, answers[nxt])
    return asked, g.get(target), len([f for f in d.facts.values() if f.writable])


def run(verbose=True):
    out = {}
    for name, ans in HOUSEHOLDS.items():
        asked, r, n = interview(2026, ans)
        never = sorted(set(ans) - set(asked))
        out[name] = {"asked": asked, "line16": str(r.value), "complete": r.complete,
                     "writable_facts": n, "never_asked": never}
        if verbose:
            print(f"{name}: {len(asked)} of {n} asked; line 16 = {r.value}; "
                  f"never asked: {never}")
    OUT.write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    run()
