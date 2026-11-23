"""Lab 56: who paid for that call? (Chapter 56)

A synthetic week of model calls at the measured sizes of Experiment 2:
1,650 individual returns, 400 business reconciliations, the nightly
evaluation suite and the Pune staff assistant. Three tagging faults are
seeded, as Owen found them in the first April ledger:
  F1 the retry wrapper re-sends a failed call without its tags
     (4% of client calls are retried once);
  F2 the nightly evaluation suite tags its calls with a system only;
  F3 the staff assistant sends no client or unit.
Step 1 attributes the week as logged. Step 2 adds the fixes: the retry
wrapper copies the tags, evaluations get the kind 'eval', the assistant
gets the kind 'staff' and the unit 'pool'. Step 3 turns on the gateway
rule that refuses any call without unit, kind and stage, and counts
what would have been refused before the fixes.
Step 4 computes cost per accepted return when 6% of returns are redone
once and 1% are abandoned after one draft.
Seed 56. Writes lab56_results.json.
Run: python3 -m chapters.ch56_economics.lab56
"""
import json
import random
from dataclasses import replace
from pathlib import Path

from levy.economics.bill import Call, Unit, attribute, per_outcome

HERE = Path(__file__).parent
G420 = "grok-4.20-0309-non-reasoning"


def sizes():
    s = json.loads((HERE / "stage_results.json").read_text())
    m = json.loads((HERE / "meter_results.json").read_text())
    z = {k: (v["prompt"] // v["calls"], v["completion"] // v["calls"])
         for k, v in s["stages"].items()}
    t = s[G420]
    z["extract"] = (t["prompt"] // t["calls"], t["completion"] // t["calls"])
    rk = [k for k in m if k.startswith("reconciliation")][0]
    z["recon"] = (m[rk]["prompt"] // m[rk]["calls"],
                  m[rk]["completion"] // m[rk]["calls"])
    z["model_doc_share"] = (s["cascade"]["model"] + s["cascade"]["person"]
                            ) / s["docs"]
    return z


def week(rng, z, fixed=False):
    calls, units = [], []
    for i in range(1650):
        u = f"R{i:04d}"
        redo = rng.random() < 0.06
        abandon = (not redo) and rng.random() < 0.01
        units.append(Unit(u, "return", f"C{i:04d}", accepted=not abandon,
                          rework=int(redo)))
        for _ in range(1 + redo):
            stages = [("extract", z["extract"])] * sum(
                rng.random() < z["model_doc_share"] for _ in range(11))
            stages += [(k, z[k]) for k in ("note", "review", "letter")]
            for st, (p, o) in stages:
                c = Call(G420, p, o, unit=u, kind="return",
                         client=f"C{i:04d}", stage=st, system="levy")
                calls.append(c)
                if rng.random() < 0.04:
                    calls.append(c if fixed else replace(
                        c, unit=None, kind=None, client=None, stage=None))
    for j in range(400):
        u = f"B{j:03d}"
        units.append(Unit(u, "recon", f"N{j % 80:02d}"))
        for _ in range(9):
            p, o = z["recon"]
            calls.append(Call(G420, p, o, unit=u, kind="recon",
                              client=f"N{j % 80:02d}", stage="exceptions",
                              system="levy"))
    for night in range(7):
        for k in range(600):
            p, o = z["review"]
            calls.append(Call(G420, p, o, system="evals",
                              **({"unit": f"E{night}", "kind": "eval",
                                  "stage": "gold"} if fixed else {})))
    for k in range(900):
        p, o = z["note"]
        calls.append(Call(G420, p, o, system="staff-assistant",
                          **({"unit": "pool", "kind": "staff",
                              "stage": "ask"} if fixed else {})))
    return calls, units


def summary(calls, units):
    b = attribute(calls)
    po = per_outcome(b, units)
    return {"calls": len(calls), "total_usd": b.total,
            "unattributed_usd": b.unattributed,
            "unattributed_share": b.unattributed / b.total,
            "by_kind": b.by_kind, "per_outcome": po}


def main():
    z = sizes()
    before, units = week(random.Random(56), z)
    after, _ = week(random.Random(56), z, fixed=True)
    out = {"before": summary(before, units), "after": summary(after, units)}
    out["gateway_would_refuse"] = sum(
        1 for c in before if not (c.unit and c.kind and c.stage))
    out["gateway_refuses_after_fixes"] = sum(
        1 for c in after if not (c.unit and c.kind and c.stage))
    (HERE / "lab56_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
