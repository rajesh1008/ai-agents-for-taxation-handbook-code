"""Offline scores versus online outcomes (Chapter 43).

Reads shadow_results.json and Chapter 42's runs_results.json and
writes analysis_results.json:
- offline (Chapter 42, guard applied) against shadow pass rates, with
  Wilson intervals, for grok-4.3 (deployed) and grok-4.20;
- the same after the hand review in review43.py;
- McNemar on the 120 stream items, deployed sample 0 against grok-4.20;
- pass rates by kind (plain items only) and by style;
- the six-batch quality chart: the stream shuffled once (seed 43) into
  six batches of 20, failure rate per batch for each deployed run, and
  three-sigma limits from the offline failure rate.
Run: python3 -m chapters.ch43_online_eval.analysis43
"""
import json
import random
from collections import defaultdict
from pathlib import Path

from levy.evals.stats import mcnemar, paired_bootstrap, wilson
from chapters.ch43_online_eval.pilot import p_chart

HERE = Path(__file__).parent
CH42 = HERE.parent / "ch42_stats_gates"


def rate(k, n):
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "rate": round(k / n, 4),
            "lo": round(lo, 4), "hi": round(hi, 4)}


def main():
    sh = json.loads((HERE / "shadow_results.json").read_text())
    r42 = json.loads((CH42 / "runs_results.json").read_text())
    off = {}
    for arm, name in (("v2_g43", "deployed"), ("v2", "g420")):
        rs = [r for r in r42 if r["arm"] == arm]
        k = sum(sum(r["pass_guard"].values()) for r in rs)
        off[name] = rate(k, 50 * len(rs))
    on, reviewed = {}, {}
    for a in sh:
        key = f"{a['arm']}_s{a['sample']}"
        k = sum(r["pass"] for r in a["rows"])
        on[key] = rate(k, len(a["rows"]))
        kr = sum(r["pass"] and not r.get("review") for r in a["rows"])
        reviewed[key] = rate(kr, len(a["rows"]))
    rows = {f"{a['arm']}_s{a['sample']}": a["rows"] for a in sh}
    d0, g = rows["deployed_s0"], rows["g420_s0"]
    mc_raw = mcnemar([r["pass"] for r in d0], [r["pass"] for r in g])
    mc_rev = mcnemar([r["pass"] for r in d0],
                     [r["pass"] and not r.get("review") for r in g])
    dep = {r["id"]: [] for r in d0}
    for key in ("deployed_s0", "deployed_s1"):
        for r in rows[key]:
            dep[r["id"]].append(r["pass"])
    g4 = {r["id"]: [r["pass"] and not r.get("review")] for r in g}
    rng = random.Random(0)
    qids = sorted(dep)
    dr = {i: sum(v) / len(v) for i, v in dep.items()}
    vals = sorted(sum(dr[rng.choice(qids)] for _ in qids) / len(qids)
                  for _ in range(10000))
    pooled = {"rate": round(sum(dr.values()) / len(qids), 4),
              "bootstrap_items": [round(vals[250], 4),
                                  round(vals[9749], 4)]}
    pb = paired_bootstrap(g4, dep)
    by_kind, by_style = {}, {}
    for key, rr in rows.items():
        bk, bs = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
        for r in rr:
            k = r["kind"] + ("*" if r["new_fact"] else "")
            bk[k][0] += r["pass"]
            bk[k][1] += 1
            if not r["new_fact"] and r["kind"] != "X":
                bs[r["style"]][0] += r["pass"]
                bs[r["style"]][1] += 1
        by_kind[key], by_style[key] = dict(bk), dict(bs)
    ids = [r["id"] for r in d0]
    random.Random(43).shuffle(ids)
    batches = [ids[i:i + 20] for i in range(0, 120, 20)]
    p_off = 1 - off["deployed"]["rate"]
    chart = {"p_offline_fail": round(p_off, 4),
             "limits_n20": [round(x, 4) for x in p_chart(p_off, 20)]}
    for key in ("deployed_s0", "deployed_s1"):
        pr = {r["id"]: r["pass"] for r in rows[key]}
        chart[key] = [round(sum(not pr[i] for i in b) / 20, 2)
                      for b in batches]
    out = {"offline": off, "online": on, "deployed_pooled": pooled, "online_reviewed": reviewed,
           "mcnemar_raw": mc_raw, "mcnemar_reviewed": mc_rev,
           "bootstrap_deployed_minus_g420_reviewed": pb,
           "by_kind": by_kind, "by_style": by_style, "chart": chart,
           "review": {k: a["review"] for k, a in
                      zip(rows, sh)}}
    (HERE / "analysis_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in
                      ("offline", "online", "deployed_pooled",
                       "online_reviewed",
                       "mcnemar_raw", "mcnemar_reviewed",
                       "bootstrap_deployed_minus_g420_reviewed",
                       "chart")}, indent=1))


if __name__ == "__main__":
    main()
