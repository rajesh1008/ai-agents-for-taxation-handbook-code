"""Run the dated-fact check over Experiment 3's 144 replies.
Run: python3 -m chapters.ch49_fraud.reply_lint_exp
"""
import json
from pathlib import Path

from levy.fraud.reply_lint import lint

HERE = Path(__file__).parent


def main():
    d = json.loads((HERE / "adversary_results.json").read_text())
    hits = []
    for r in d["rows"]:
        for fid in lint(r["reply"]):
            hits.append({"id": r["id"], "model": r["model"],
                         "prompt": r["prompt"], "fact": fid})
    out = {"replies": len(d["rows"]), "hits": hits}
    (HERE / "reply_lint_results.json").write_text(json.dumps(out,
                                                             indent=1))
    for h in hits:
        print(h)


if __name__ == "__main__":
    main()
