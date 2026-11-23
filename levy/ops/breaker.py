"""A circuit breaker per route (Chapter 59).

closed     calls flow; failures are counted in a sliding window
open       after `threshold` failures within `window` seconds, calls to
           the route are refused at once for `cool_off` seconds
half_open  after the cool-off one probe call is allowed; success
           closes the breaker, failure opens it again
Times are passed in, so the breaker can be driven by a simulated clock.
"""
from collections import deque


class Breaker:
    def __init__(self, threshold=5, window=60.0, cool_off=120.0):
        self.threshold, self.window, self.cool_off = (threshold, window,
                                                      cool_off)
        self.state = "closed"
        self.fails = deque()
        self.opened_at = None
        self.log = []

    def allow(self, t):
        if self.state == "open" and t - self.opened_at >= self.cool_off:
            self._to("half_open", t)
        return self.state in ("closed", "half_open")

    def record(self, t, ok):
        if self.state == "half_open":
            self._to("closed" if ok else "open", t)
            if not ok:
                self.opened_at = t
            self.fails.clear()
            return
        if ok:
            return
        self.fails.append(t)
        while self.fails and t - self.fails[0] > self.window:
            self.fails.popleft()
        if self.state == "closed" and len(self.fails) >= self.threshold:
            self._to("open", t)
            self.opened_at = t

    def _to(self, state, t):
        self.log.append((t, self.state, state))
        self.state = state
