"""Budgets, quotas and kill switches (Chapter 56).

A Meter sees every call before it is sent. It refuses a call that would
take a unit over its cap, refuses calls beyond a per-minute token rate
and trips the kill switch for a stage when the stage's spend in a
window passes a multiple of its expected spend. A tripped stage stays
off until a named person resets it.
"""
from collections import defaultdict, deque
from dataclasses import dataclass, field

ALLOW, DENY_UNIT, DENY_RATE, DENY_MONTH, TRIPPED = (
    "allow", "deny_unit", "deny_rate", "deny_month", "tripped")


@dataclass
class Meter:
    unit_cap: float
    month_cap: float
    tokens_per_min: int
    expected_per_hour: dict           # stage -> expected USD per hour
    trip_multiple: float = 5.0
    unit_spend: dict = field(default_factory=lambda: defaultdict(float))
    month_spend: float = 0.0
    window: deque = field(default_factory=deque)     # (t, tokens)
    stage_hist: dict = field(default_factory=lambda: defaultdict(deque))
    tripped: dict = field(default_factory=dict)      # stage -> time
    log: list = field(default_factory=list)

    def request(self, t, unit, stage, tokens, usd):
        """t in seconds. Returns a decision; charges only when allowed."""
        if stage in self.tripped:
            return self._log(t, unit, stage, TRIPPED)
        if self.unit_spend[unit] + usd > self.unit_cap:
            return self._log(t, unit, stage, DENY_UNIT)
        if self.month_spend + usd > self.month_cap:
            return self._log(t, unit, stage, DENY_MONTH)
        while self.window and self.window[0][0] <= t - 60:
            self.window.popleft()
        if sum(k for _, k in self.window) + tokens > self.tokens_per_min:
            return self._log(t, unit, stage, DENY_RATE)
        h = self.stage_hist[stage]
        while h and h[0][0] <= t - 3600:
            h.popleft()
        exp = self.expected_per_hour.get(stage)
        if exp is not None and sum(u for _, u in h) + usd > (
                self.trip_multiple * exp):
            self.tripped[stage] = t
            return self._log(t, unit, stage, TRIPPED)
        self.window.append((t, tokens))
        h.append((t, usd))
        self.unit_spend[unit] += usd
        self.month_spend += usd
        return self._log(t, unit, stage, ALLOW)

    def reset(self, stage, who):
        if not who:
            raise ValueError("a named person resets a kill switch")
        self.tripped.pop(stage, None)
        self.log.append(("reset", stage, who))

    def _log(self, t, unit, stage, d):
        self.log.append((t, unit, stage, d))
        return d
