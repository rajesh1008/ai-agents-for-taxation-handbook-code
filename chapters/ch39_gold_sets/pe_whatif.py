"""Chapter 39: the earned income credit behind Chapter 38's W questions.

Runs in the PolicyEngine virtual environment (see pe_oracle.py):
  python pe_whatif.py w_cases.json eitc_w_results.json
w_cases.json holds [question id, engine gold, case input] for the ten
W questions (written by `python3 -m chapters.ch39_gold_sets.pe_whatif
--export` in the book's own environment). For each, it reads
PolicyEngine's EITC before and after $5,000 more wages on the first
W-2, the change the question asks about.
"""
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent


def export(dst):
    from chapters.ch38_eval_foundations import desk
    data = HERE.parents[1] / "evals" / "datasets" / "ashgrove51"
    out = []
    for q in desk.questions():
        if q["kind"] == "W":
            rec = json.loads((data / f"{q['case']}.json").read_text())
            out.append([q["id"], q["gold"], rec["input"]])
    Path(dst).write_text(json.dumps(out))


def run(src, dst):
    sys.path.insert(0, str(HERE))
    from pe_oracle import situation
    from policyengine_us import Simulation
    rows = []
    for qid, gold, c in json.loads(Path(src).read_text()):
        more = copy.deepcopy(c)
        w = float(more["w2s"][0]["wages"]) + 5000
        more["w2s"][0]["wages"] = str(w)
        e = [float(Simulation(situation=situation(x)).calculate(
            "eitc", 2025)[0]) for x in (c, more)]
        rows.append({"question": qid, "case": c["case_id"],
                     "engine_gold": gold, "eitc_before": round(e[0]),
                     "eitc_after": round(e[1]),
                     "eitc_change": round(e[1] - e[0])})
    Path(dst).write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "--export":
        export(HERE / "w_cases.json")
    else:
        run(sys.argv[1], sys.argv[2])
