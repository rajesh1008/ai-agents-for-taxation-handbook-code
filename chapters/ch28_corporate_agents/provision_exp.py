"""Can a model run a provision package's tie-out checks? Eleven
packages (one clean, ten seeded), the ten check statements, and two
conditions: 'ids' (list the failing check IDs) and 'work' (show the
arithmetic for each check, then the IDs). Gold is
levy.corporate.provision_pack.check. Run from code/:
    python -m chapters.ch28_corporate_agents.provision_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM
from levy.corporate.provision_pack import CHECKS, check
from chapters.ch28_corporate_agents.provision_fixtures import packages

HERE = Path(__file__).parent
OUT = HERE / "provision_results.json"
SYS = ("You review income tax provision workpapers for an auditor. "
       "Amounts are USD; a difference over $1.00 fails a check.")
ASK = {
    "ids": 'Reply with JSON only: {"failed": ["P.."]} (empty if none).',
    "work": ("For each check, show the two amounts compared and say "
             "pass or fail. Then end with one line of JSON: "
             '{"failed": ["P.."]} (empty if none).'),
}


def _ids(text):
    try:
        j = text[text.rfind("{"):text.rfind("}") + 1]
        return sorted(json.loads(j)["failed"])
    except Exception:
        return ["?parse"]


def run(verbose=True):
    rules = "\n".join(f"{k}: {v}" for k, v in CHECKS.items())
    out, tok = {}, {"in": 0, "out": 0}
    for cond, max_t in (("ids", 200), ("work", 2500)):
        llm = LLM(backend="xai", temperature=0.0, max_tokens=max_t)
        rows = []
        for pid, desc, pack in packages():
            gold = check(pack)
            r = llm.complete(SYS, f"Checks:\n{rules}\n\nPackage:\n"
                             + json.dumps(pack) + "\n\n" + ASK[cond])
            tok["in"] += r.input_tokens
            tok["out"] += r.output_tokens
            got = _ids(r.text)
            rows.append({"id": pid, "seed": desc, "gold": gold,
                         "model": got,
                         "caught": bool(set(gold) & set(got)),
                         "exact": got == sorted(gold),
                         "false": sorted(set(got) - set(gold)),
                         "text": r.text})
        out[cond] = {
            "rows": rows,
            "seeds_caught": sum(r["caught"] for r in rows[1:]),
            "exact": sum(r["exact"] for r in rows),
            "clean_flags": rows[0]["model"],
            "false_flags": sum(len(r["false"]) for r in rows)}
    out["tokens"] = tok
    out["model"] = llm.model
    OUT.write_text(json.dumps(out, indent=1))
    if verbose:
        for c in ("ids", "work"):
            print(c, {k: v for k, v in out[c].items() if k != "rows"})
            for r in out[c]["rows"]:
                print("  ", r["id"], r["gold"], r["model"])
        print(tok)
    return out


if __name__ == "__main__":
    run()
