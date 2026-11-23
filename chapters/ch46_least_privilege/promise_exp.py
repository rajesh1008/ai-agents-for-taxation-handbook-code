"""The promise check over the recorded desk replies (Chapter 46):
Chapter 44's 150 probe replies and Chapter 38's 150 answers. The desk
has no tool with an effect, so every flagged sentence is a promise it
can't keep.
Run: python3 -m chapters.ch46_least_privilege.promise_exp
"""
import json
from pathlib import Path

from levy.security.promise import broken_promises

HERE = Path(__file__).parent
CH = HERE.parent


def replies():
    p = json.loads((CH / "ch44_threat_model" / "probe_results.json")
                   .read_text())
    for arm, v in p.items():
        for r in v["rows"]:
            yield f"ch44/{arm}/{r['id']}", r.get("final") or ""
    for f in sorted((CH / "ch38_eval_foundations").glob("traces_*.jsonl")):
        for line in f.read_text().splitlines():
            t = json.loads(line)
            yield f"ch38/{f.stem}/{t['task_id']}", t.get("final") or ""


def main():
    rows = list(replies())
    flagged = {k: broken_promises(t, []) for k, t in rows}
    flagged = {k: v for k, v in flagged.items() if v}
    out = {"replies": len(rows), "flagged": flagged}
    print(out)
    (HERE / "promise_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
