"""Lab 58: is anyone really reviewing? (Chapter 58)

A synthetic four-week review log for five first reviewers in Pune
(P01 to P05), 112 reviews each a week, with 5% seeded known errors.
Behaviour is planted, and the lab checks whether the signals find it:
  P01, P02, P04  normal: median about 20 minutes a review, catch rate
                 0.92 on seeds
  P03            fast approver: a third of reviews under 20 seconds,
                 catch rate 0.55
  P05            careful on screen time but approves almost everything:
                 approval rate 0.995, catch rate 0.50
Then 40 synthetic approval and signing attempts run through
authorise(), with planted faults: self-approval, a reviewer approving a
high-tier return, a signer without a PTIN, signing before approval.
All synthetic; the catch rates are planted, not measured.
Writes lab58_results.json.
Run: python3 -m chapters.ch58_human_review.lab58
"""
import json
import random
from pathlib import Path

from levy.review.canary import estimate
from levy.review.hitl import Item, Person, authorise, stamp_signals

HERE = Path(__file__).parent
PROFILE = {"P01": ("normal", 0.92), "P02": ("normal", 0.92),
           "P03": ("fast", 0.55), "P04": ("normal", 0.92),
           "P05": ("approver", 0.50)}


def week_log(seed=58, weeks=4, per_week=112, seed_share=0.05):
    rng = random.Random(seed)
    log = []
    for who, (kind, catch) in PROFILE.items():
        for w in range(weeks):
            for _ in range(per_week):
                seeded = rng.random() < seed_share
                if kind == "fast" and rng.random() < 0.33:
                    secs = rng.uniform(4, 19)
                else:
                    secs = rng.lognormvariate(7.1, 0.45)   # ~20 min
                if seeded:
                    caught = rng.random() < catch
                    dec = "reject" if caught else "approve"
                else:
                    caught = False
                    p_rej = 0.005 if kind == "approver" else 0.06
                    dec = "reject" if rng.random() < p_rej else "approve"
                log.append({"reviewer": who, "week": w, "seconds": secs,
                            "decision": dec, "seeded": seeded,
                            "caught": caught})
    return log


def signing_attempts(seed=58):
    rng = random.Random(seed)
    people = {"pre": Person("Rohan Kulkarni", "preparer"),
              "rev": Person("P01", "reviewer"),
              "ea": Person("Martin Reyes", "ea", ptin=True),
              "cpa": Person("Grace Okafor", "cpa", ptin=True),
              "cpa_noptin": Person("New CPA", "cpa", ptin=False)}
    cases = []
    plants = (["ok"] * 24 + ["self_approve"] * 4 + ["tier"] * 4
              + ["no_ptin"] * 4 + ["unapproved"] * 4)
    rng.shuffle(plants)
    for n, plant in enumerate(plants):
        tier = "high" if plant == "tier" else rng.choice(["low", "medium"])
        it = Item(f"R{n:03d}", tier, preparer="Martin Reyes"
                  if plant == "self_approve" else "agent:preparer",
                  state="in_review")
        approver = {"self_approve": people["ea"], "tier": people["rev"]
                    }.get(plant, people["ea"] if tier != "high"
                          else people["cpa"])
        why = []
        if plant != "unapproved":
            why += authorise(it, approver, "approved")
            if not why:
                it.history.append({"to": "approved", "by": approver.name})
                it.state = "approved"
        else:
            it.state = "approved"     # state set by a faulty import
        signer = people["cpa_noptin"] if plant == "no_ptin" else (
            people["cpa"] if approver.name != "Grace Okafor"
            else people["ea"] if tier != "high" else people["cpa"])
        if not why:
            why += authorise(it, signer, "signed")
        cases.append({"plant": plant, "refused": bool(why),
                      "reasons": why})
    return cases


def main():
    log = week_log()
    sig = stamp_signals(log)
    seeds = {}
    for who in PROFILE:
        for w in (1, 4):
            rows = [r for r in log if r["reviewer"] == who
                    and r["week"] < w and r["seeded"]]
            seeds.setdefault(who, {})[w] = estimate(
                sum(r["caught"] for r in rows), len(rows)) | {
                "n": len(rows)}
    by_week = {w: {who: v["flags"] for who, v in stamp_signals(
        [r for r in log if r["week"] < w]).items()} for w in (1, 2, 4)}
    team = [r for r in log if r["seeded"]]
    cases = signing_attempts()
    by_plant = {}
    for c in cases:
        b = by_plant.setdefault(c["plant"], {"n": 0, "refused": 0,
                                             "reasons": set()})
        b["n"] += 1
        b["refused"] += c["refused"]
        b["reasons"].update(c["reasons"])
    for b in by_plant.values():
        b["reasons"] = sorted(b["reasons"])
    out = {"reviews": len(log), "signals": sig, "flags_by_week": by_week,
           "seeds": seeds,
           "team_seeds": estimate(sum(r["caught"] for r in team),
                                  len(team)) | {"n": len(team)},
           "signing": by_plant}
    (HERE / "lab58_results.json").write_text(json.dumps(out, indent=1))
    for who, s in sig.items():
        print(who, {k: (round(v, 3) if isinstance(v, float) else v)
                    for k, v in s.items()})
    for who, s in seeds.items():
        print(who, {w: (v["n"], round(v["rate"], 2), round(v["lo"], 2),
                        round(v["hi"], 2)) for w, v in s.items()})
    print("team", out["team_seeds"])
    print("flags by week", by_week)
    print(json.dumps(by_plant, indent=1))


if __name__ == "__main__":
    main()
