"""Readiness gates for people who work with agents (Chapter 62).

A gate is passed on evidence, and every rate is judged by its Wilson
lower bound, so that 9 of 10 seeded errors caught doesn't count as
proof of a 90% catch rate. Records are what the firm already keeps:
gold-set results (Chapter 39), seeded-error results from the review
queue (Chapter 58) and sign-offs.
"""
from dataclasses import dataclass, field
from typing import Dict, List

from levy.evals.stats import wilson

# role -> list of (gate id, description, kind, threshold, min n)
GATES = {
    "preparer": [
        ("P1", "prepares gold returns by hand", "rate", 0.70, 20),
        ("P2", "finds the planted gap in a document set", "rate", 0.50,
         10),
    ],
    "agent_reviewer": [
        ("R1", "catches seeded errors in agent drafts", "rate", 0.75, 34),
        ("R2", "few false alarms on right drafts", "max_rate", 0.15, 34),
        ("R3", "names the error family it found", "rate", 0.60, 20),
    ],
    "signer": [
        ("S1", "catches seeded errors at sign-off", "rate", 0.80, 34),
        ("S2", "credential on file (CPA, EA or attorney)", "flag", 1, 1),
    ],
    "evaluator": [
        ("E1", "builds a gold item another person verifies", "count", 10,
         10),
        ("E2", "reads a scorecard: interval, silent errors", "rate",
         0.55, 10),
    ],
}
ORDER = ["preparer", "agent_reviewer", "signer", "evaluator"]


@dataclass
class Record:
    person: str
    results: Dict[str, List[int]] = field(default_factory=dict)
    # gate id -> [successes, trials]; flags use [1, 1]


def gate(g, rec: Record) -> Dict:
    gid, desc, kind, thr, min_n = g
    k, n = rec.results.get(gid, [0, 0])
    if n < min_n:
        return {"gate": gid, "passed": False, "why": f"n {n} < {min_n}"}
    if kind == "rate":
        lo, _ = wilson(k, n)
        return {"gate": gid, "passed": lo >= thr, "lower": round(lo, 3),
                "why": f"{k}/{n}"}
    if kind == "max_rate":
        _, hi = wilson(k, n)
        return {"gate": gid, "passed": hi <= thr, "upper": round(hi, 3),
                "why": f"{k}/{n}"}
    if kind == "count":
        return {"gate": gid, "passed": k >= thr, "why": f"{k}"}
    return {"gate": gid, "passed": k >= thr, "why": "flag"}


def readiness(rec: Record) -> Dict:
    """Highest role whose gates, and every earlier role's, all pass;
    the signer and evaluator tracks are independent of each other."""
    out = {r: [gate(g, rec) for g in GATES[r]] for r in GATES}
    ok = {r: all(x["passed"] for x in out[r]) for r in GATES}
    level = None
    if ok["preparer"]:
        level = "preparer"
        if ok["agent_reviewer"]:
            level = "agent_reviewer"
            if ok["signer"]:
                level = "signer"
    nxt = [x["gate"] for r in ORDER[:3] for x in out[r]
           if not x["passed"]]
    return {"person": rec.person, "level": level,
            "evaluator": ok["evaluator"], "next_gates": nxt[:3],
            "gates": out}


def seeds_needed(target: float, observed: float, max_n: int = 500) -> int:
    """Smallest n at which an observed catch rate would clear the
    target with its Wilson lower bound (or -1 if none up to max_n)."""
    for n in range(1, max_n + 1):
        if wilson(round(observed * n), n)[0] >= target:
            return n
    return -1
