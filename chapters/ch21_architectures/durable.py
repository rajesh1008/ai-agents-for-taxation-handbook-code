"""Retries without idempotency send twice; with an idempotency key they do not.

A four-step job (read facts, run engine, save workpaper, queue client draft) runs
for 200 cases. Each step can crash after its side effect and before the runner
records completion (probability 0.1 per step, seed 21). The runner retries the
whole job from its last recorded step.

  naive      steps re-run on retry; the outbox accepts every write
  journaled  each step carries the key case:step; the outbox and the workpaper
             store ignore a key they have already seen

    python -m chapters.ch21_architectures.durable
"""
from __future__ import annotations

import json
import random
from pathlib import Path

HERE = Path(__file__).parent
STEPS = ["read_facts", "run_engine", "save_workpaper", "queue_draft"]
SIDE_EFFECTS = {"save_workpaper", "queue_draft"}


def run(mode: str, n=200, p=0.1, seed=21):
    rnd = random.Random(seed)
    writes = {s: [] for s in SIDE_EFFECTS}
    seen = set()
    retries = 0
    for case in range(n):
        done = 0                                   # last recorded step
        while done < len(STEPS):
            crashed = False
            for i in range(done, len(STEPS)):
                step = STEPS[i]
                key = f"{case}:{step}"
                if step in SIDE_EFFECTS:
                    if mode == "naive" or key not in seen:
                        writes[step].append(key)
                        seen.add(key)
                if rnd.random() < p:               # crash before recording
                    crashed = True
                    retries += 1
                    break
                done = i + 1
            if not crashed:
                break
    dup = {s: len(v) - len(set(v)) for s, v in writes.items()}
    return dict(mode=mode, cases=n, retries=retries, duplicate_workpapers=dup["save_workpaper"],
                duplicate_client_drafts=dup["queue_draft"])


def main():
    out = [run("naive"), run("journaled")]
    (HERE / "durable_results.json").write_text(json.dumps(out, indent=1))
    for r in out:
        print(r)


if __name__ == "__main__":
    main()
