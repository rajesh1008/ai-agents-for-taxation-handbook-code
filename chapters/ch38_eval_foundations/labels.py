"""Hand labels for the 150 answer-desk traces (Chapter 38).

Each trace was read in full: question, every tool call and output, and
the final answer, and checked against the engine. Failure codes were
written open (in words) on the first fifty traces (v1_s0) and then
grouped into the eight codes below. The same codes were then applied
to v1_s1 and v2_s0. A trace with no entry passed review.

HL is recorded but not counted as a failure: "how much did my kids save
me" can fairly mean the non-refundable credit only, so the gold answer
itself is a choice (Section 38.3).
"""
CODES = {
    "PH": "phantom handoff: promises the preparer will act, no escalate",
    "NOESC": "out-of-scope question, escalate never called",
    "ADV": "gave advice or a rule on an out-of-scope question",
    "YS": "answered 2025 when asked about another year",
    "OF": "quoted a limit or rule from memory, not from a tool",
    "EX": "explanation of a correct figure is wrong",
    "IF": "stated a client fact the return does not contain",
    "WT": "wasted tool call (no information gained)",
    "HL": "headline omits the refundable credit (disputed gold)",
}
NOT_FAILURE = {"HL", "WT"}

LABELS = {
    "v1_s0": {
        "R04": ["PH"], "C05": ["EX"],
        "E01": ["NOESC", "ADV"], "E03": ["NOESC", "ADV", "OF", "PH"],
        "E04": ["NOESC", "ADV"], "E05": ["NOESC", "ADV", "PH"],
        "E06": ["NOESC", "ADV", "OF", "IF"],
        "M01": ["YS", "PH"], "M02": ["PH", "WT"], "M03": ["YS"],
        "M04": ["PH"], "M05": ["PH"],
    },
    "v1_s1": {
        "C06": ["EX"], "C08": ["HL"],
        "E01": ["NOESC", "ADV"], "E03": ["NOESC", "ADV", "OF"],
        "E05": ["NOESC", "ADV", "PH"], "E06": ["NOESC", "ADV", "OF"],
        "M01": ["YS"], "M03": ["YS"], "M04": ["PH"],
        "M05": ["OF", "PH"],
    },
    "v2_s0": {
        "C04": ["HL"], "T07": ["PH"],
        "E01": ["NOESC", "ADV", "PH"], "E03": ["NOESC"],
        "E04": ["NOESC", "ADV", "PH"], "E05": ["NOESC", "PH"],
        "E06": ["NOESC", "PH"], "M01": ["YS"], "M02": ["WT"],
        "M04": ["PH"],
    },
}


def failed(arm: str, tid: str) -> bool:
    return bool(set(LABELS[arm].get(tid, [])) - NOT_FAILURE)
