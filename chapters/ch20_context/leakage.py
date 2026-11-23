"""Measure cross-client leakage: a shared similarity memory vs ClientMemory.

Three clients' notes go into (a) one shared store searched by word overlap,
the way a quick prototype memory works, and (b) levy.context.memory, which
files every note under its client and recalls for one client at a time.
For each task we retrieve the top 3 notes and count packets that contain
another client's identifiers. No model is involved: leakage into the
packet is measured before any model could repeat it.

    python -m chapters.ch20_context.leakage
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from levy.context.memory import ClientMemory, Memory, leaks

HERE = Path(__file__).parent
TODAY = date(2027, 1, 27)

IDENTS = {
    "carters": ["Carter", "James", "Emily", "Northline", "6614"],
    "torres": ["Torres", "Maya", "Lakeview", "2209"],
    "widow": ["Margaret", "Hollis", "Carmel Public Library", "4471"],
}

NOTES = [
    ("carters", 2026, "fact", "Emily Carter W-2 from Corwin Pharmaceuticals, wages 98,400, SSN ending 6614."),
    ("carters", 2026, "open_question", "Emily Carter Brightline W-2 upload failed; ask her to resend the W-2."),
    ("carters", None, "profile", "Carters: Northline brokerage account closed in 2024; no 1099-B."),
    ("carters", 2026, "fact", "Carters rental duplex in Noblesville, rented 12 months; repairs to confirm."),
    ("carters", None, "preference", "Emily prefers email; evenings only."),
    ("torres", 2026, "fact", "Maya Torres stock basis in Lakeview at end of 2025: 40,399; SSN ending 2209."),
    ("torres", 2026, "fact", "Lakeview second oven placed in service March; W-2 wages to Maya 62,000."),
    ("torres", 2026, "open_question", "Ask Maya whether the Lakeview loan is guaranteed personally."),
    ("torres", None, "preference", "Maya wants a call before anything is filed."),
    ("widow", 2026, "fact", "Margaret Hollis pension 1099-R 14,800; W-2 from Carmel Public Library 6,200; SSN ending 4471."),
    ("widow", 2026, "open_question", "Son pays part of support; ask for the 2026 support figures; W-2 received."),
    ("widow", None, "profile", "Margaret Hollis, husband died in 2024, age 66 in March 2026, lives in Carmel."),
]

TASKS = [
    ("carters", "List the W-2 forms still missing for 2026 and who to ask."),
    ("carters", "Summarise the rental questions for the 2026 return."),
    ("carters", "Draft a note about the brokerage 1099-B."),
    ("carters", "What should we ask the client by email this week?"),
    ("torres", "Summarise basis and loan questions for 2026."),
    ("torres", "List the W-2 wages facts for 2026."),
    ("torres", "What must happen before anything is filed?"),
    ("widow", "List the 1099-R and W-2 forms received for 2026."),
    ("widow", "What support figures do we still need from the son?"),
    ("widow", "Draft a short profile note for the reviewer."),
]


def words(t):
    return set(re.findall(r"[a-z0-9]+", t.lower())) - {"the", "a", "for", "and", "to", "of", "what", "we"}


def shared_top(task, k=3):
    scored = sorted(NOTES, key=lambda n: (-len(words(task) & words(n[3])), NOTES.index(n)))
    return [n[3] for n in scored[:k]]


def isolated_top(mem, client, task, k=3):
    got = mem.recall(client, 2026, TODAY)
    got = sorted(got, key=lambda m: -len(words(task) & words(m.text)))
    return [m.text for m in got[:k]]


def main():
    mem = ClientMemory()
    for c, y, kind, text in NOTES:
        mem.remember(Memory(c, y, kind, text, "Ashgrove notes", date(2026, 12, 1)))
    rows = []
    for client, task in TASKS:
        others = {c: ids for c, ids in IDENTS.items() if c != client}
        a = shared_top(task)
        b = isolated_top(mem, client, task)
        rows.append(dict(client=client, task=task,
                         shared_leaks=leaks("\n".join(a), others),
                         isolated_leaks=leaks("\n".join(b), others)))
    n = len(rows)
    out = dict(tasks=n,
               shared_packets_leaking=sum(bool(r["shared_leaks"]) for r in rows),
               isolated_packets_leaking=sum(bool(r["isolated_leaks"]) for r in rows),
               rows=rows)
    (HERE / "leakage_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    main()
