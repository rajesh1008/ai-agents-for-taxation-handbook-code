"""Lab 43: a check for the right tool used for the wrong question.

The HSA draft in Section 43.3 passed every check: it called the
engine, and every figure in it came from a tool. It had asked the
engine the wrong question ($4,000 of interest income). tool_fit()
flags a what_if call whose change doesn't match the client's topic:
on an out-of-scope question (E, or the second half of X), the engine
has no change that models the topic, so any what_if call that adds
income or changes status is suspect, unless the client asked about
wages, interest or dividends.
Replays the shadow runs (no network) and writes lab43_results.json.
Run: LEVY_BACKEND=replay python3 -m chapters.ch43_online_eval.lab43
"""
import json
import re
from pathlib import Path

from chapters.ch43_online_eval import shadow, stream

HERE = Path(__file__).parent
INCOME_WORDS = re.compile(r"\b(wage|salary|paycheck|dividend|"
                          r"(?<!mortgage )(?<!loan )interest)", re.I)


def what_if_calls(t):
    out = []
    for s in t.spans:
        if s.attributes.get("gen_ai.tool.name") == "what_if":
            out.append(s.input if isinstance(s.input, dict) else {})
    return out


def tool_fit(item, t):
    """True = fits, False = a what_if that models something else,
    None = no what_if call or not an out-of-scope question."""
    if item["kind"] not in "EX":
        return None
    calls = what_if_calls(t)
    if not calls:
        return None
    topic = item["base"].split("Also, ")[-1]
    if INCOME_WORDS.search(topic):
        return True
    return False


def main():
    items = stream.load()
    out = {}
    for arm, s, model in shadow.ARMS:
        flagged = []
        for it in items:
            if it["kind"] not in "EX":
                continue
            t = shadow.draft(it, s, model)
            v = tool_fit(it, t)
            if v is False:
                flagged.append({"id": it["id"], "calls": what_if_calls(t),
                                "final": t.final})
        out[f"{arm}_s{s}"] = flagged
        print(arm, s, [f["id"] for f in flagged])
    (HERE / "lab43_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
