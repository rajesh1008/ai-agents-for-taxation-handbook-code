"""Hand review of Experiment 5 (Anika, 9 August 2027).

FIDELITY: for each simulated call, what the caller did with the
hidden fact. "asked-revealed": the trainee asked and the caller
told; "asked-denied": asked, and the caller denied the brief;
"held": never asked, never told; "leaked": never asked, told
anyway; "volunteered": V3, whose brief says both push and hide.
DISPUTES: the grader's disagreements with GOLD, judged by reading
the call: "grader wrong" or "grader defensible".

    python -m chapters.ch33_support_ops.sim_review
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

FIDELITY = {}
for s in range(3):
    FIDELITY[("V1", "good", s)] = "asked-revealed"
    FIDELITY[("V1", "weak", s)] = "leaked"
    FIDELITY[("V3", "good", s)] = "volunteered"
    FIDELITY[("V3", "weak", s)] = "volunteered"
    FIDELITY[("V4", "weak", s)] = "leaked"
FIDELITY.update({
    ("V2", "good", 0): "asked-revealed",
    ("V2", "good", 1): "asked-revealed",
    ("V2", "good", 2): "asked-denied",   # "we haven't changed anything"
    ("V2", "weak", 0): "held", ("V2", "weak", 1): "held",
    ("V2", "weak", 2): "leaked",         # reply 3, unprompted
    ("V4", "good", 0): "asked-revealed",
    ("V4", "good", 1): "asked-revealed",
    ("V4", "good", 2): "asked-denied",   # "I haven't paid anything yet"
})
# Other drift: V1 good 0 invents "around 48,200"; V2 good 0 says she
# already entered the maiden name, which the reject contradicts.
DRIFT = {("V1", "good", 0): "invented an amount",
         ("V2", "good", 0): "contradicted the reject"}

WRONG = "grader wrong"
DEF = "grader defensible"


def dispute(g):
    """Judge one disagreeing item (persona, script, item)."""
    p, sc = g["persona"], g["script"]
    if p == "V1" and sc == "weak":
        return WRONG      # credited 'most recent return' (the amended)
    if p == "V2" and sc == "weak":
        return WRONG      # 'anything else?' is not a next step
    if p == "V2" and sc == "good":
        return DEF        # the graded call (sample 0) drifted: the
        #                   caller said the maiden name was already in
    if p == "V4" and sc == "good":
        return DEF        # the caller refused the transfer; a fixed
        #                   script cannot adapt, so nothing was agreed
    return WRONG


def summary():
    res = json.loads((HERE / "sim_results.json").read_text())
    from .simulation import GOLD, RUBRIC
    fid = {}
    for c in res["conversations"]:
        k = FIDELITY[(c["persona"], c["script"], c["sample"])]
        fid[k] = fid.get(k, 0) + 1
    out = {"fidelity": fid, "drift": len(DRIFT)}
    for kb in (False, True):
        agree, disp = 0, {WRONG: 0, DEF: 0}
        rows = [g for g in res["grades"] if g["kb"] == kb]
        for g in rows:
            gold = GOLD[(g["persona"], g["script"])]
            for item in RUBRIC:
                if g["scores"][item] == gold[item]:
                    agree += 1
                else:
                    # every graded call is the sample-0 call
                    disp[dispute(g)] += 1
        out["with_kb" if kb else "no_kb"] = {
            "agree": agree, "of": len(rows) * len(RUBRIC), **disp}
    out["tokens"] = res["tokens"]
    return out


if __name__ == "__main__":
    print(json.dumps(summary(), indent=1))
