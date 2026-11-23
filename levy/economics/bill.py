"""Attributing model spend to work (Chapter 56).

Every call carries tags: the unit of work (a return, a reconciliation,
a memo), the client, the stage and the system. A call without a unit
or stage is 'unattributed' and is reported, never spread silently.
Cost per outcome divides the spend on a kind of work by the units that
were accepted, so rework and abandoned drafts land on the good units.
"""
from collections import defaultdict
from dataclasses import dataclass, field

from levy.economics.prices import cost

UNATTRIBUTED = "unattributed"


@dataclass
class Call:
    model: str
    inp: int
    out: int
    cached: int = 0
    batch: bool = False
    unit: str = None
    kind: str = None        # return, recon, memo ...
    client: str = None
    stage: str = None
    system: str = None

    @property
    def usd(self):
        return cost(self.model, self.inp, self.out, self.cached, self.batch)


@dataclass
class Unit:
    unit: str
    kind: str
    client: str
    accepted: bool = True
    review_min: float = 0.0
    rework: int = 0


@dataclass
class Bill:
    by_stage: dict = field(default_factory=dict)
    by_kind: dict = field(default_factory=dict)
    by_unit: dict = field(default_factory=dict)
    unattributed: float = 0.0
    total: float = 0.0


def attribute(calls):
    st, kd, un = defaultdict(float), defaultdict(float), defaultdict(float)
    b = Bill()
    for c in calls:
        u = c.usd
        b.total += u
        if not c.unit or not c.stage or not c.kind:
            b.unattributed += u
            continue
        st[(c.kind, c.stage)] += u
        kd[c.kind] += u
        un[c.unit] += u
    b.by_stage, b.by_kind, b.by_unit = dict(st), dict(kd), dict(un)
    return b


def per_outcome(bill, units, rate_per_hour=0.0):
    """Cost per accepted unit by kind: model spend plus review time,
    divided by accepted units only."""
    out = {}
    kinds = {u.kind for u in units}
    for k in kinds:
        us = [u for u in units if u.kind == k]
        acc = sum(1 for u in us if u.accepted)
        model = bill.by_kind.get(k, 0.0)
        human = sum(u.review_min for u in us) / 60 * rate_per_hour
        out[k] = {"units": len(us), "accepted": acc,
                  "model_usd": model, "human_usd": human,
                  "per_unit": (model + human) / len(us) if us else 0.0,
                  "per_accepted": (model + human) / acc if acc else None}
    return out
