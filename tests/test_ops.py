"""Tests for the circuit breaker and the degradation ladder
(Chapter 59)."""
from levy.ops.breaker import Breaker
from levy.ops.ladder import HOLD, choose


def test_breaker_opens_probes_and_closes():
    b = Breaker(threshold=3, window=60, cool_off=120)
    for t in (0, 10, 20):
        assert b.allow(t)
        b.record(t, False)
    assert b.state == "open" and not b.allow(30)
    assert b.allow(141) and b.state == "half_open"
    b.record(141, False)
    assert b.state == "open"
    assert b.allow(262)
    b.record(262, True)
    assert b.state == "closed"


def test_breaker_window_forgets_old_failures():
    b = Breaker(threshold=3, window=60)
    for t in (0, 100, 200):
        b.record(t, False)
    assert b.state == "closed"


def test_ladder_falls_through_routes():
    br = {k: Breaker(threshold=1) for k in
          ("global", "global:g43", "us", "local")}
    assert choose("extract", br, 0).level == 0
    br["global"].record(0, False)
    assert choose("extract", br, 1).level == 1
    assert choose("letter", br, 1).level == 1
    assert choose("note", br, 1) is HOLD
    br["global:g43"].record(1, False)
    assert choose("extract", br, 2).level == 2
    br["us"].record(2, False)
    br["local"].record(2, False)
    assert choose("extract", br, 3).level == 4


def test_ladder_respects_client_routes():
    br = {k: Breaker() for k in ("global", "global:g43", "us", "local")}
    assert choose("extract", br, 0, allowed={"local"}).level == 3
    assert choose("extract", br, 0, allowed={"us", "local"}).level == 2
    assert choose("note", br, 0, allowed={"local"}) is HOLD
    br["local"].state = "open"
    br["local"].opened_at = 0
    assert choose("extract", br, 1, allowed={"local"}).level == 4
