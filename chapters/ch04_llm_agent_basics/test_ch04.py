import random
from levy.agents.autonomy import Effect, Level, gate
from chapters.ch04_llm_agent_basics.sampling import (CANDIDATES, STALE,
                                                     softmax, sample)


def test_temperature_zero_is_greedy():
    p = softmax(CANDIDATES, 0)
    assert p["15,750"] == 1.0


def test_higher_temperature_flattens():
    assert softmax(CANDIDATES, 1.5)["15,750"] < \
        softmax(CANDIDATES, 0.5)["15,750"]


def test_sampling_is_reproducible_with_seed():
    p = softmax(CANDIDATES, 1.0)
    a = [sample(p, random.Random(3)) for _ in range(5)]
    b = [sample(p, random.Random(3)) for _ in range(5)]
    assert a == b


def test_money_is_never_autonomous():
    for lvl in Level:
        assert not gate(lvl, Effect.MONEY, approved_by="Rebecca").allowed


def test_filing_needs_a_named_approver():
    d = gate(Level.ACT_BOUNDED, Effect.FILE)
    assert not d.allowed and d.needs_approval
    assert gate(Level.ACT_BOUNDED, Effect.FILE,
                approved_by="Rebecca Lang").allowed


def test_assist_level_is_read_only():
    assert gate(Level.ASSIST, Effect.READ).allowed
    assert not gate(Level.ASSIST, Effect.DRAFT).allowed
    assert not gate(Level.ANSWER, Effect.READ).allowed


def test_greedy_is_consistent_not_correct():
    assert softmax(STALE, 0)["15,750"] == 0.0
