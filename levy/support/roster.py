"""Half-hour staffing and shift rostering.

requirement(): Erlang C agents per interval, then scheduled heads
after shrinkage. roster(): the cheapest set of shifts covering the
heads in every interval, as an integer programme (scipy milp)."""
from dataclasses import dataclass

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from .erlang import agents_for, scheduled


@dataclass(frozen=True)
class Shift:
    name: str
    start: int      # first interval index
    length: int     # intervals
    breaks: tuple = ()  # offsets of unpaid half-hour breaks
    cost: float = 1.0   # per paid interval

    def covers(self, i):
        k = i - self.start
        return 0 <= k < self.length and k not in self.breaks

    @property
    def paid(self):
        return self.length - len(self.breaks)


def requirement(volumes, aht, target, t, shrinkage, max_occ=1.0):
    """Per interval: (agents on phones, heads to schedule)."""
    out = []
    for v in volumes:
        n = agents_for(v, aht, target, t, max_occ) if v else 0
        out.append((n, scheduled(n, shrinkage)))
    return out


def shift_menu(n_intervals, full=17, part=8, step=1,
               break_offsets=(8,), part_time=True):
    """Full shifts of 17 intervals (8.5 h) with one unpaid half-hour
    break, and part-time shifts of 8 (4 h) at 5% more per paid hour,
    starting at every interval that fits. break_offsets lists where
    in a full shift the break may fall; each is its own shift."""
    menu = []
    for s in range(0, n_intervals - full + 1, step):
        for b in break_offsets:
            menu.append(Shift(f"F{s:02d}b{b}", s, full, (b,)))
    if part_time:
        for s in range(0, n_intervals - part + 1, step):
            menu.append(Shift(f"P{s:02d}", s, part, (), 1.05))
    return menu


def roster(heads, menu, max_part_share=None):
    """Minimum paid cost covering heads[i] in every interval.

    Returns {shift name: count}. max_part_share caps part-time
    heads as a share of all heads, a common contract limit."""
    m, k = len(heads), len(menu)
    a = np.array([[1 if sh.covers(i) else 0 for sh in menu]
                  for i in range(m)])
    c = np.array([sh.cost * sh.paid for sh in menu])
    cons = [LinearConstraint(a, lb=np.array(heads), ub=np.inf)]
    if max_part_share is not None:
        row = np.array([(1 - max_part_share) if sh.name[0] == "P"
                        else -max_part_share for sh in menu])
        cons.append(LinearConstraint(row[None, :], ub=0))
    res = milp(c, constraints=cons, integrality=np.ones(k),
               bounds=Bounds(0, np.inf))
    if not res.success:
        raise RuntimeError(res.message)
    x = np.round(res.x).astype(int)
    return {sh.name: int(n) for sh, n in zip(menu, x) if n}


def coverage(plan, menu, m):
    by = {sh.name: sh for sh in menu}
    return [sum(n for name, n in plan.items() if by[name].covers(i))
            for i in range(m)]


def paid_hours(plan, menu):
    by = {sh.name: sh for sh in menu}
    return sum(n * by[name].paid for name, n in plan.items()) / 2
