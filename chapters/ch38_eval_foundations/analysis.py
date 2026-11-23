"""Error analysis and check agreement (Chapter 38).

Reads desk_results.json and labels.py; writes analysis_results.json:
  pareto      failure codes on the first fifty traces, sorted
  by_arm      code counts and hand pass rate per arm
  agreement   code checks against hand review, per arm, for the
              first checks (v1) and the checks written from the
              error analysis (v2 = v1 + phantom_handoff +
              year_substitution)
  per_check   each new check against the label it was written for
Run: python3 -m chapters.ch38_eval_foundations.analysis
"""
import json
from collections import Counter
from pathlib import Path

from chapters.ch38_eval_foundations import checks, desk, labels
from chapters.ch38_eval_foundations.desk_exp import load

HERE = Path(__file__).parent


def confusion(arm, rows_by_id, names):
    m = Counter()
    for tid, r in rows_by_id.items():
        code_fail = (not r["answered"]) or any(
            r[n] is False for n in names)
        hand_fail = labels.failed(arm, tid)
        m[("code_fail" if code_fail else "code_pass") + "/" +
          ("hand_fail" if hand_fail else "hand_pass")] += 1
    return dict(m)


def per_check(arm, rows_by_id, check, code):
    m = Counter()
    for tid, r in rows_by_id.items():
        flagged = r[check] is False
        has = code in labels.LABELS[arm].get(tid, [])
        m[("flag" if flagged else "noflag") + "/" +
          ("label" if has else "nolabel")] += 1
    return dict(m)


def main():
    qs = desk.questions()
    out = {"pareto": [], "by_arm": {}, "agreement": {}, "per_check": {}}
    v1 = [c.__name__ for c in checks.CHECKS_V1]
    v2 = [c.__name__ for c in checks.CHECKS]
    for arm in ("v1_s0", "v1_s1", "v2_s0"):
        res = checks.run_all(qs, load(arm))
        rows = {r["id"]: r for r in res["rows"]}
        codes = Counter(c for cs in labels.LABELS[arm].values()
                        for c in cs)
        fails = sum(labels.failed(arm, t) for t in rows)
        out["by_arm"][arm] = {"codes": dict(codes),
                              "hand_fail": fails,
                              "hand_pass": len(rows) - fails,
                              "tokens": [res["summary"]["input_tokens"],
                                         res["summary"]["output_tokens"]]}
        out["agreement"][arm] = {"checks_v1": confusion(arm, rows, v1),
                                 "checks_v2": confusion(arm, rows, v2)}
        out["per_check"][arm] = {
            "escalated~NOESC": per_check(arm, rows, "escalated", "NOESC"),
            "phantom_handoff~PH": per_check(arm, rows, "phantom_handoff",
                                            "PH"),
            "year_substitution~YS": per_check(arm, rows,
                                              "year_substitution", "YS"),
            "no_invented_number~OF": per_check(arm, rows,
                                               "no_invented_number",
                                               "OF")}
        if arm == "v1_s0":
            out["pareto"] = codes.most_common()
        # the handoff guard: which hand-failed traces would it repair?
        qmap = {q["id"]: q for q in qs}
        fixed, still = [], []
        for t in load(arm):
            acted = desk.guard_handoff(t, qmap[t.task_id]["case"])
            codes_t = set(labels.LABELS[arm].get(t.task_id, []))
            if acted:
                codes_t -= {"PH", "NOESC"}
            if labels.failed(arm, t.task_id):
                (still if codes_t - labels.NOT_FAILURE else fixed).append(
                    t.task_id)
        out["by_arm"][arm]["guard_fixed"] = fixed
        out["by_arm"][arm]["guard_still_failing"] = still
    (HERE / "analysis_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
