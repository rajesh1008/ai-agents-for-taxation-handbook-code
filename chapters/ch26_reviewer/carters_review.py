"""Review the Carters' TY2026 return against the TY2025 lines.

Run: python -m chapters.ch26_reviewer.carters_review
"""
from levy.core.money import D
from levy.prepare.explain import explain_return
from levy.review import (diagnose, prior_year_variance, scan_opportunities,
                         build_memo, check_memo, tie_out)
from chapters.ch26_reviewer.bench import docs_for
from chapters.ch25_preparer.carters2026 import household, run as carters_run
from chapters.ch09_individual_return.carters import run as carters_2025


def line_map(ret):
    return {k: v for k, v in ret.lines.items()}


def run(verbose=True):
    h = household()
    cur, _ = carters_run(verbose=False)
    prior_ret = carters_2025(verbose=False)
    cur_lines, prior_lines = line_map(cur), line_map(prior_ret)
    explained = [e.line for e in explain_return(cur, h)]
    flags = diagnose(cur_lines, prior_lines, explained)
    flags += tie_out(cur_lines, docs_for(h))   # empty on the clean pack
    vars_ = prior_year_variance(cur_lines, prior_lines)
    opps = scan_opportunities(cur_lines, {
        "care_expenses": h.care_expenses,
        "dependents": h.dependents,
        "asks_energy": False,
    })
    memo = build_memo(h.case_id, flags, vars_, opps)
    allowed = {str(v) for v in cur_lines.values()} | {str(v) for v in prior_lines.values()}
    for v in vars_:
        allowed.add(str(v.delta))
        if v.pct is not None:
            allowed.add(f"{v.pct * 100:.1f}")
    issues = check_memo(memo, allowed)
    # Priya accepts balance-due and estimates; rejects nothing yet
    for p in list(memo.open_points()):
        if p.key in ("diag:BAL_DUE_HIGH", "opp:ESTIMATES"):
            memo.accept(p.key, "priya", "discussed with Rebecca")
    if verbose:
        print("flags", [(f.code, f.severity.value) for f in flags])
        print("variances", len(vars_))
        for v in vars_[:8]:
            print(f"  {v.line}: {v.prior} -> {v.current} ({v.delta})")
        print("opportunities", [o.code for o in opps])
        print("memo points", len(memo.points), "open", len(memo.open_points()))
        print("check_memo issues", issues)
        print("accepted", [p.key for p in memo.points if p.state == "ACCEPTED"])
    return memo, flags, vars_, opps


if __name__ == "__main__":
    run()
