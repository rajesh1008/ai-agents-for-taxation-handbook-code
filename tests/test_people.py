from levy.people.apprentice import Mix, Staffing, per_junior, practice_cost
from levy.people.skills import Record, gate, readiness, seeds_needed


def test_small_samples_do_not_pass_rate_gates():
    g = ("R1", "x", "rate", 0.75, 34)
    assert not gate(g, Record("a", {"R1": [10, 10]}))["passed"]
    assert gate(g, Record("a", {"R1": [38, 40]}))["passed"]


def test_readiness_levels_and_tracks():
    full = {"P1": [30, 32], "P2": [10, 10], "R1": [38, 40],
            "R2": [1, 40], "R3": [18, 20], "S1": [37, 40], "S2": [1, 1]}
    assert readiness(Record("b", full))["level"] == "signer"
    no_cred = dict(full, S2=[0, 1])
    assert readiness(Record("b", no_cred))["level"] == "agent_reviewer"
    ev = readiness(Record("c", {"E1": [12, 12], "E2": [9, 10]}))
    assert ev["level"] is None and ev["evaluator"]


def test_seeds_needed_monotone():
    assert seeds_needed(0.8, 1.0) == 16
    assert seeds_needed(0.8, 0.9) > seeds_needed(0.8, 0.95)


def test_apprentice_shift():
    mix = Mix(100, {"s": 0.5, "c": 0.5}, {"s": 60, "c": 120})
    st = Staffing(2, {"s": 1.0, "c": 0.2})
    assert per_junior(mix, st) == {"hands_on": 30.0, "reviewed": 0.0}
    st2 = Staffing(2, {"s": 1.0, "c": 0.2}, ("s",))
    assert per_junior(mix, st2) == {"hands_on": 5.0, "reviewed": 25.0}
    c = practice_cost(10, mix, "c", 2, 60.0, seeds=10)
    assert c["hours_per_junior"] == 21.0 and c["usd"] == 2520
