from levy.procure.diligence import QUESTIONS, assess
from levy.procure.scorecard import (card, compare, demo_odds,
                                    rank_stability, supports_claim)
from levy.procure.tco import Firm, Option, breakeven_returns, cost


def _rows(pattern, slice_="clean"):
    return [{"id": f"d{i}", "right": c == "1", "check_ok": c != "x",
             "slice": slice_} for i, c in enumerate(pattern)]


def test_card_counts_silent_and_caught():
    rows = _rows("1110x1") + _rows("10", "messy")
    for i, r in enumerate(rows):
        r["id"] = f"r{i}"
    c = card(rows)
    assert c["n"] == 8 and c["right"] == 5
    assert c["silent"] == 2 and c["caught"] == 1
    assert c["slices"]["messy"] == {"right": 1, "n": 2, "rate": 0.5}
    assert c["lo"] < c["rate"] < c["hi"]


def test_claim_needs_a_large_clean_sample():
    s = supports_claim(72, 72, 0.99)
    assert not s["supported"] and s["n_needed_if_perfect"] == 299
    assert supports_claim(400, 400, 0.99)["supported"]


def test_demo_odds_and_rank_stability():
    rows = _rows("1" * 9 + "0")
    assert demo_odds(rows, 10) == 0.0
    assert demo_odds(_rows("1" * 20), 10) == 1.0
    a, b = _rows("1" * 10), _rows("1" * 9 + "0")
    r = rank_stability(a, b, 10, draws=2000)
    assert r["b_ahead"] == 0 and 0 < r["a_ahead"] < 1
    assert compare(a, b) == {"only_a": 1, "only_b": 0, "p": 1.0}


def test_tco_and_breakeven():
    o = Option("x", one_off=1000, fixed_per_year=100, per_return=1,
               eval_per_year=0, review_min_saved=0, prep_min_saved=6)
    f = Firm([100, 100], preparer_rate=60, reviewer_rate=0)
    c = cost(o, f)
    assert c["spend"] == 1000 + 2 * (100 + 100)
    assert c["saved"] == 2 * 100 * 6
    n = breakeven_returns(o, f)
    assert cost(o, Firm([n, n], 60, 0))["net"] >= 0
    assert cost(o, Firm([n - 1, n - 1], 60, 0))["net"] < 0


def test_diligence_blocks_and_gaps():
    good = {q[0]: ("no" if q[0] == "D01" else "yes") for q in QUESTIONS}
    assert assess(good)["decision"] == "pilot"
    bad = dict(good, E03="no", S02="partial")
    r = assess(bad)
    assert r["blockers"] == ["E03"] and r["gaps"] == ["S02"]
    assert r["decision"] == "stop"
