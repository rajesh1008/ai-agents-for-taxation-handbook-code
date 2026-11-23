"""Free vs grounded review-memo drafting (xAI, cached).

Run: python -m chapters.ch26_reviewer.memo_exp
"""
import json
from pathlib import Path
from levy.llm.client import LLM
from levy.review.memo import check_memo, ReviewMemo, Point
from chapters.ch26_reviewer.carters_review import run as review_run

HERE = Path(__file__).parent
OUT = HERE / "memo_exp_results.json"

SYS = ("You write tax review memos. Reply with JSON "
       "{\"points\": [{\"key\": \"...\", \"text\": \"...\"}]}. "
       "Use only figures given in the user message.")


def run(verbose=True):
    memo, flags, vars_, opps = review_run(verbose=False)
    # allowed figures from memo sources
    allowed = set()
    for f in flags:
        allowed.add(str(f.amount))
    for v in vars_:
        allowed.update({str(v.current), str(v.prior), str(v.delta)})
    findings = {
        "flags": [{"code": f.code, "msg": f.message, "amount": str(f.amount)}
                  for f in flags],
        "variances": [{"line": v.line, "prior": str(v.prior),
                       "current": str(v.current), "delta": str(v.delta)}
                      for v in vars_[:6]],
        "opportunities": [{"code": o.code, "msg": o.message} for o in opps],
    }
    llm = LLM(backend="xai", temperature=0.0, max_tokens=600)
    free = llm.complete(
        SYS, "Write a short review memo for the Carters' 2026 return. "
             "Invent typical review points if needed.")
    grounded = llm.complete(
        SYS, "Write a short review memo using ONLY these findings:\n"
             + json.dumps(findings))

    def parse(text, prefix):
        try:
            obj = json.loads(text[text.find("{"):text.rfind("}") + 1])
            pts = [Point(f"{prefix}:{p.get('key', i)}", p.get("text", ""),
                         "model") for i, p in enumerate(obj.get("points", []))]
        except Exception:
            pts = [Point(f"{prefix}:raw", text[:500], "model")]
        m = ReviewMemo("CARTER-2026", pts)
        check_memo(m, allowed)
        return m

    free_m, ground_m = parse(free.text, "free"), parse(grounded.text, "gnd")
    out = {
        "free_points": len(free_m.points),
        "free_issues": len(free_m.issues),
        "grounded_points": len(ground_m.points),
        "grounded_issues": len(ground_m.issues),
        "free_issue_list": free_m.issues[:10],
        "grounded_issue_list": ground_m.issues[:10],
        "structured_open": len(memo.open_points()),
        "structured_accepted": sum(1 for p in memo.points if p.state == "ACCEPTED"),
    }
    OUT.write_text(json.dumps(out, indent=2))
    if verbose:
        print(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    run()
