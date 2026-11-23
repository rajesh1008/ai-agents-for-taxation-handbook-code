"""Experiment 1: a month of requests through the gateway (Chapter 57).

A synthetic May 2028 of 20,000 model requests from Levy's agents, the
evaluation suite and staff tools, built from the season's mix. Six
faults are seeded at rates Owen chose from the April logs' categories
(the rates are illustrative):
  untagged retries 3%, alias slugs from a developer's branch 1%,
  a raw SSN in the text 0.3% (a third each dashed, spaced, or bare
  nine digits after "ref"), return information for a client
  who opted out of cloud models 0.5%, a us_only client sent to the
  global endpoint 0.4%, a model not approved for the task 1%.
Every request goes through levy/gateway/policy.decide(); the SSN check
runs the Chapter 45 detector on the actual text. Seed 57.
No model calls. Writes gateway_results.json.
Run: python3 -m chapters.ch57_model_strategy.gateway_exp
"""
import json
import random
from collections import Counter
from pathlib import Path

from levy.gateway.policy import Request, decide

HERE = Path(__file__).parent
G420, G43 = "grok-4.20-0309-non-reasoning", "grok-4.3"
MIX = [("extract", G420, 0.46), ("note", G420, 0.12),
       ("review", G420, 0.12), ("letter", G420, 0.12),
       ("categorise", G420, 0.10), ("law_to_facts", G43, 0.05),
       ("memo", G43, 0.03)]
FAULTS = {"untagged": 0.03, "alias": 0.01, "identifier": 0.003,
          "opted_out": 0.005, "residency": 0.004, "unapproved": 0.01}


def ssn(rng):
    while True:
        a = rng.randint(1, 899)
        if a != 666:
            return f"{a:03d}-{rng.randint(1, 99):02d}-{rng.randint(1, 9999):04d}"


def make(rng, i):
    r = rng.random()
    acc = 0.0
    for task, model, share in MIX:
        acc += share
        if r <= acc:
            break
    client = f"C{rng.randint(1, 4950):04d}"
    text = (f"Task {task} for client {client}. Box 1 wages "
            f"{rng.randint(20, 240)},{rng.randint(100, 999)}.00")
    req = Request(task=task, model=model, endpoint="global", text=text,
                  unit=f"U{i:05d}", kind="return", stage=task,
                  system="levy", client=client, return_info=True,
                  consent=True)
    seeded = []
    for f, p in FAULTS.items():
        if rng.random() < p:
            seeded.append(f)
    for f in seeded:
        if f == "untagged":
            req.unit = req.stage = None
        elif f == "alias":
            req.model = ("grok-4.20-non-reasoning-latest" if model == G420
                         else "grok-4.3-latest")
        elif f == "identifier":
            v, form = ssn(rng), rng.choice(["dashed", "spaced", "bare"])
            if form == "dashed":
                req.text += f" SSN {v}"
            elif form == "spaced":
                req.text += f" taxpayer id {v.replace('-', ' ')}"
            else:
                req.text += f" ref {v.replace('-', '')}"
            seeded[seeded.index("identifier")] = "identifier:" + form
        elif f == "opted_out":
            req.consent = False
        elif f == "residency":
            req.us_only = True
        elif f == "unapproved":
            req.model = G43 if task in ("letter", "note") else "grok-4.7"
    return req, seeded


def main():
    rng = random.Random(57)
    reasons, by_fault, caught = Counter(), Counter(), Counter()
    clean_refused, allowed, n_faulty = 0, 0, 0
    combos = Counter()
    for i in range(20_000):
        req, seeded = make(rng, i)
        d = decide(req)
        allowed += d.allow
        n_faulty += bool(seeded)
        for f in seeded:
            by_fault[f] += 1
            caught[f] += not d.allow
        if not seeded and not d.allow:
            clean_refused += 1
        for w in d.reasons:
            reasons[w] += 1
        if len(d.reasons) > 1:
            combos[" + ".join(d.reasons)] += 1
    out = {"requests": 20_000, "allowed": allowed,
           "refused": 20_000 - allowed, "with_a_fault": n_faulty,
           "clean_refused": clean_refused, "reasons": dict(reasons),
           "seeded": dict(by_fault), "caught": dict(caught),
           "multi_reason": dict(combos.most_common(6))}
    (HERE / "gateway_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
