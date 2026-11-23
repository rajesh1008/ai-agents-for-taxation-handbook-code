"""Experiment 2 (Chapter 52): what the firm keeps, and for how long.

A synthetic inventory of Ashgrove's stores in March 2028: current
clients (4,300 individual returns, 650 business), and former
individual clients whose last return was filed between 2019 and 2026.
Each store has the retention basis the firm's written policy gives
it. Source documents and the client file are kept until the
three-year assessment period after filing closes (a business purpose:
defending the return); the copy of the return is also kept under
6107(b) until three years after the close of the return period (30
June after filing). Stores the agents added in 2027 (model cache,
vector index, gateway log, desk shadow log, Pune viewer cache) have
no stated basis. The check runs on 13 March 2028 and again as a
projection on 30 June 2029. It also counts the consumers whose
information the firm maintains, which decides the 314.6 exemption.
Run: python3 -m chapters.ch52_security_rules.retention_exp
"""
import json
import random
from datetime import date
from pathlib import Path

from levy.compliance.retention import Record, by_store, past_due

HERE = Path(__file__).parent
TODAY = date(2028, 3, 13)
LATER = date(2029, 6, 30)
FORMER = {2019: 240, 2020: 260, 2021: 280, 2022: 300, 2023: 320,
          2024: 340, 2025: 360, 2026: 380, 2027: 400}
DERIVED = ["model_cache", "vector_index", "gateway_log",
           "shadow_log", "pune_viewer_cache"]


def records(seed=52):
    rng = random.Random(seed)
    out, people = [], {}
    clients = []
    for i in range(4300):
        clients.append((f"C{i:04d}", 2028, rng.random() < 0.45, True))
    for y, n in FORMER.items():
        for k in range(n):
            clients.append((f"F{y}{k:03d}", y, rng.random() < 0.45,
                            False))
    for cid, last_year, joint, current in clients:
        people[cid] = 2 if joint else 1
        used = date(last_year, rng.randint(2, 4), rng.randint(1, 28))
        stmt = date(last_year + 3, 4, 15)
        ret6107 = date(last_year + 3, 6, 30)
        out.append(Record("documents", cid, used, stmt,
                          "assessment period"))
        out.append(Record("client_file", cid, used,
                          max(stmt, ret6107), "6107(b); assessment"))
        if last_year >= 2027 or current:
            for s in DERIVED:
                if s == "pune_viewer_cache" and rng.random() > 0.24:
                    continue
                out.append(Record(s, cid, used))
    return out, people


def consumers(recs, people, on):
    held = {r.client for r in recs}
    return sum(people[c] for c in held)


def main():
    recs, people = records()
    out = {}
    for label, day in (("today", TODAY), ("projection", LATER)):
        due = past_due(recs, day)
        dset = set(due)
        kept = [r for r in recs if r not in dset]
        out[label] = {
            "records": len(recs), "past_due": len(due),
            "by_store": by_store(due),
            "clients_past_due": len({r.client for r in due}),
            "consumers_held": consumers(recs, people, day),
            "consumers_after_disposal": consumers(kept, people, day),
        }
        print(label, out[label])
    cur = sum(people[c] for c in people if c.startswith("C"))
    out["current_consumers"] = cur
    out["current_clients_individual"] = 4300
    out["former_clients"] = sum(FORMER.values())
    print("current consumers", cur)
    (HERE / "retention_results.json").write_text(
        json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
