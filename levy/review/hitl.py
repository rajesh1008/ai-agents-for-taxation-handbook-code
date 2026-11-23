"""The human in the loop: review states, authority and review quality
(Chapter 58).

A review item moves through fixed states. Every transition is recorded
with who made it, when, and how long the item was open on their screen.
authorise() says whether a person may make a transition, from the
item's risk tier and the person's role, and enforces four eyes:
nobody approves or signs work they prepared or corrected.
stamp_signals() reads a review log and reports the patterns that
suggest a review didn't happen.
"""
from dataclasses import dataclass, field
from statistics import median

STATES = ("proposed", "in_review", "approved", "rejected", "escalated",
          "signed", "returned")
MOVES = {
    "proposed": {"in_review"},
    "in_review": {"approved", "rejected", "escalated"},
    "escalated": {"in_review"},
    "rejected": {"returned"},
    "returned": {"proposed"},
    "approved": {"signed", "in_review"},
    "signed": set(),
}
# who may approve and sign, by risk tier (Ashgrove's policy)
APPROVE = {"low": {"preparer", "reviewer", "ea", "cpa", "partner"},
           "medium": {"reviewer", "ea", "cpa", "partner"},
           "high": {"cpa", "partner"},
           "judgement": {"partner"}}
SIGN = {"low": {"ea", "cpa", "partner"}, "medium": {"ea", "cpa", "partner"},
        "high": {"cpa", "partner"}, "judgement": {"partner"}}


@dataclass
class Person:
    name: str
    role: str
    ptin: bool = False


@dataclass
class Item:
    id: str
    tier: str
    preparer: str              # a person's name or 'agent:<name>'
    state: str = "proposed"
    history: list = field(default_factory=list)
    correctors: set = field(default_factory=set)   # changed a figure


def authorise(item, person, to):
    """Return a list of reasons the move is refused; empty if allowed."""
    why = []
    if to not in MOVES[item.state]:
        why.append(f"no move {item.state}->{to}")
    if (to in ("approved", "signed")
            and person.name in {item.preparer} | item.correctors):
        why.append("four eyes")
    if to == "approved" and person.role not in APPROVE[item.tier]:
        why.append("role cannot approve tier " + item.tier)
    if to == "signed":
        if person.role not in SIGN[item.tier]:
            why.append("role cannot sign tier " + item.tier)
        if not person.ptin:
            why.append("signer has no PTIN")
        approvers = [h["by"] for h in item.history if h["to"] == "approved"]
        if not approvers:
            why.append("not approved")
    return why


def move(item, person, to, t, seconds=0.0, note=""):
    why = authorise(item, person, to)
    if why:
        raise PermissionError("; ".join(why))
    item.history.append({"from": item.state, "to": to, "by": person.name,
                         "t": t, "seconds": seconds, "note": note})
    item.state = to
    return item


def stamp_signals(log, fast=20.0, fast_share=0.25, approve_margin=0.03,
                  target=0.8, streak=40, min_items=30):
    """log: list of dicts with reviewer, seconds, decision ('approve',
    'reject', 'escalate'), seeded (True if a known error was planted),
    caught (for seeded items). Returns per-reviewer signals and flags:
      fast          more than fast_share of reviews under fast seconds
      approve_high  approval rate more than approve_margin above the
                    team median
      missed_seeds  the Wilson upper bound of the seed catch rate is
                    below target
    The longest run of approvals is reported; with threshold streak it
    is also counted as 'streak_raw' (Lab 58 shows why it isn't a flag).
    """
    from levy.evals.stats import wilson
    by = {}
    for r in log:
        by.setdefault(r["reviewer"], []).append(r)
    out = {}
    for who, rows in sorted(by.items()):
        if len(rows) < min_items:
            continue
        secs = [r["seconds"] for r in rows]
        appr = [r["decision"] == "approve" for r in rows]
        run = best = 0
        for a in appr:
            run = run + 1 if a else 0
            best = max(best, run)
        seeded = [r for r in rows if r.get("seeded")]
        caught = sum(r["caught"] for r in seeded)
        out[who] = {
            "items": len(rows),
            "median_s": median(secs),
            "share_fast": sum(s < fast for s in secs) / len(rows),
            "approve_rate": sum(appr) / len(rows),
            "longest_approve_run": best,
            "streak_raw": best >= streak,
            "seeded": len(seeded),
            "seeded_caught": caught,
            "seed_hi": wilson(caught, len(seeded))[1] if seeded else 1.0,
        }
    team = median(v["approve_rate"] for v in out.values()) if out else 0
    for v in out.values():
        v["flags"] = [n for n, hit in (
            ("fast", v["share_fast"] > fast_share),
            ("approve_high", v["approve_rate"] > team + approve_margin),
            ("missed_seeds", v["seeded"] >= 3 and v["seed_hi"] < target),
        ) if hit]
    return out
