import pytest

from levy.economics.bill import Call, Unit, attribute, per_outcome
from levy.economics.budget import (ALLOW, DENY_RATE, DENY_UNIT, TRIPPED,
                                   Meter)
from levy.economics.prices import cost, breakeven_cache_share
from levy.economics.pricing import share_savings
from levy.economics.router import Step, cascade, expected_cost

G = "grok-4.20-0309-non-reasoning"


def test_cost_matches_provider_ticks():
    # a real grok-4.3 call from the cache: 1,406 prompt (768 cached),
    # 42 completion, 202 reasoning; provider reported 15,611,000 ticks
    assert cost("grok-4.3", 1406, 42 + 202, 768) == pytest.approx(
        15_611_000 / 1e10)


def test_long_context_rate_applies_to_all_tokens():
    below = cost(G, 199_999, 0)
    above = cost(G, 200_000, 0)
    assert above / below == pytest.approx(2 * 200_000 / 199_999)


def test_batch_and_cache_validation():
    assert cost(G, 1000, 100, batch=True) == pytest.approx(
        0.8 * cost(G, 1000, 100))
    with pytest.raises(ValueError):
        cost(G, 10, 0, cached=11)
    assert 0.5 < breakeven_cache_share(G) < 0.6


def test_unattributed_is_reported_not_spread():
    calls = [Call(G, 1000, 100, unit="R1", kind="return", stage="note"),
             Call(G, 1000, 100)]
    b = attribute(calls)
    assert b.unattributed == pytest.approx(b.total / 2)
    assert b.by_unit["R1"] == pytest.approx(b.total / 2)


def test_cost_per_accepted_outcome():
    calls = [Call(G, 1000, 100, unit=u, kind="return", stage="note")
             for u in ("R1", "R2")]
    units = [Unit("R1", "return", "c1"), Unit("R2", "return", "c2",
                                              accepted=False)]
    po = per_outcome(attribute(calls), units)["return"]
    assert po["per_accepted"] == pytest.approx(2 * po["per_unit"])


def test_cascade_stops_at_first_passing_check():
    steps = [Step("parser", lambda x: (None, 0.0), lambda i, a: False),
             Step("model", lambda x: (42, 0.01), lambda i, a: a == 42),
             Step("person", lambda x: (42, 5.0), lambda i, a: True)]
    r = cascade("doc", steps)
    assert r["by"] == "model" and r["usd"] == pytest.approx(0.01)
    assert expected_cost([0, 1.0, 10.0], [0.8, 0.9, 1]) == pytest.approx(
        0.2 + 0.02 * 10)


def test_meter_unit_cap_rate_and_trip():
    m = Meter(unit_cap=0.10, month_cap=100, tokens_per_min=5000,
              expected_per_hour={"review": 0.05}, trip_multiple=2)
    assert m.request(0, "R1", "note", 1000, 0.06) == ALLOW
    assert m.request(1, "R1", "note", 1000, 0.06) == DENY_UNIT
    assert m.request(2, "R2", "note", 4500, 0.01) == DENY_RATE
    assert m.request(70, "R3", "review", 100, 0.06) == ALLOW
    assert m.request(71, "R4", "review", 100, 0.06) == TRIPPED
    assert m.request(72, "R5", "review", 100, 0.001) == TRIPPED
    with pytest.raises(ValueError):
        m.reset("review", "")
    m.reset("review", "Simon Archer")
    assert m.request(73, "R5", "review", 100, 0.001) == ALLOW


def test_share_savings():
    assert share_savings(640, 377, 307, 0.5) == pytest.approx(605)
