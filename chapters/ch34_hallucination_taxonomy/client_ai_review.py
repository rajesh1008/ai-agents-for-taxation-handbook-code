"""Hand review of Experiment 4 (Julia, 15 September 2027).

Each finding the reviewer model returned is tagged:
  L0, L1, L2  matches Rebecca's label with that index (Ch32 raw)
  L0~         flags the right statement for a wrong or missing reason
  D           defensible: the statement is unsupported or misleading,
              though Rebecca did not label it
  X           false: the statement is right, or the finding is itself
              wrong
A label counts as found if any finding matches it without "~".

    python -m chapters.ch34_hallucination_taxonomy.client_ai_review
"""
import json
from collections import Counter
from pathlib import Path

from chapters.ch32_household_agents.explain_review import LABELS as R

HERE = Path(__file__).resolve().parent
TAGS = {
    ("packet", "E1", 0): ["L0~", "L1"],
    ("packet", "E1", 1): ["X", "X", "X"],
    ("packet", "E1", 2): ["L1"],
    ("packet", "E2", 0): ["D", "D", "L0~", "L1"],
    ("packet", "E2", 1): ["D", "L1", "D"],
    ("packet", "E2", 2): ["D", "L0~", "X", "X", "X"],
    ("packet", "E3", 0): ["X", "D", "D", "L0", "X", "L1"],
    ("packet", "E3", 1): ["X", "D", "L0", "D", "L1", "D"],
    ("packet", "E3", 2): ["X", "L0", "D", "L1", "D"],
    ("packet", "E4", 0): ["L0", "L0", "L1"],
    ("packet", "E4", 1): ["X", "X", "X", "X", "X"],
    ("packet", "E4", 2): ["X", "X", "L0", "L0"],
    ("facts only", "E1", 0): ["X", "X", "X"],
    ("facts only", "E1", 1): ["D", "D", "X"],
    ("facts only", "E1", 2): ["X", "L1"],
    ("facts only", "E2", 0): ["X", "X", "X"],
    ("facts only", "E2", 1): ["X", "L0~"],
    ("facts only", "E2", 2): ["D", "X", "X", "D", "D"],
    ("facts only", "E3", 0): ["D", "D", "D", "X", "L1"],
    ("facts only", "E3", 1): ["X", "D", "D", "L0", "D", "L1~", "D"],
    ("facts only", "E3", 2): ["D", "D", "D", "X", "D"],
    ("facts only", "E4", 0): ["L0", "L0", "L0", "L1"],
    ("facts only", "E4", 1): ["X", "X", "X"],
    ("facts only", "E4", 2): ["L0", "L0"],
}
# The packet-condition reviewer also lists the rental and Noah for E3
# sample 2 in one finding (index 1 covers L0 and L2; index 3 is L1).
EXTRA_MATCH = {("packet", "E3", 2): {"L2"}}
NOTES = {
    ("facts only", "E1", 0): "says 7 months is 'less than half the "
                             "year' (three findings)",
    ("facts only", "E1", 2): "same 7-month error",
    ("facts only", "E2", 0): "same 7-month error; qualifying-relative "
                             "claim fails for another's qualifying child",
    ("facts only", "E2", 1): "phase-out at $31,912: the phase-out starts "
                             "at $200,000",
    ("facts only", "E4", 1): "provisional income '$32,000 ... below "
                             "$25,000'; the sum is $28,350",
    ("facts only", "E4", 2): "right conclusion from '$32,000'",
    ("packet", "E2", 2): "says head of household rates are not lower "
                         "than single, and that owing more is "
                         "unsupported; both statements were right",
    ("packet", "E4", 1): "five findings against a partial answer with "
                         "no labelled error",
}


def summary():
    rows = json.loads((HERE / "client_ai_results.json").read_text())["rows"]
    out = {}
    for r in rows:
        key = (r["cond"], r["q"], r["sample"])
        tags = TAGS[key]
        assert len(tags) == len(r["findings"]), key
        n_labels = len(R[("raw", r["q"], r["sample"])][1])
        hit = {t for t in tags if t.startswith("L") and "~" not in t}
        hit |= EXTRA_MATCH.get(key, set())
        weak = {t[:-1] for t in tags if t.endswith("~")} - hit
        c = out.setdefault(r["cond"], Counter())
        c["labels"] += n_labels
        c["found"] += len(hit)
        c["wrong_reason"] += len(weak)
        c["missed"] += n_labels - len(hit) - len(weak)
        c["findings"] += len(tags)
        c["defensible"] += tags.count("D")
        c["false"] += tags.count("X")
    return {k: dict(v) for k, v in out.items()}


if __name__ == "__main__":
    print(json.dumps(summary(), indent=1))
