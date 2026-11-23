"""Tests for review states, authority, review signals and canaries
(Chapter 58)."""
import pytest

from levy.review.canary import detect_drop, estimate, seeds_for_width
from levy.review.hitl import Item, Person, authorise, move, stamp_signals

EA = Person("Martin Reyes", "ea", ptin=True)
CPA = Person("Grace Okafor", "cpa", ptin=True)
REV = Person("P01", "reviewer")


def test_happy_path_and_history():
    it = Item("R1", "medium", preparer="agent:preparer")
    move(it, REV, "in_review", t=1)
    move(it, EA, "approved", t=2, seconds=900)
    move(it, CPA, "signed", t=3)
    assert it.state == "signed"
    assert [h["to"] for h in it.history] == ["in_review", "approved",
                                             "signed"]


def test_four_eyes_and_tier():
    it = Item("R2", "medium", preparer="Martin Reyes", state="in_review")
    assert "four eyes" in authorise(it, EA, "approved")
    fixed = Item("R2b", "low", preparer="agent:p", state="in_review",
                 correctors={"P01"})
    assert "four eyes" in authorise(fixed, REV, "approved")
    hi = Item("R3", "high", preparer="agent:preparer", state="in_review")
    assert authorise(hi, REV, "approved") == [
        "role cannot approve tier high"]
    assert authorise(hi, CPA, "approved") == []


def test_signing_rules():
    it = Item("R4", "low", preparer="agent:preparer", state="approved")
    assert "not approved" in authorise(it, CPA, "signed")
    it.history.append({"to": "approved", "by": "P01"})
    assert authorise(it, Person("X", "cpa"), "signed") == [
        "signer has no PTIN"]
    with pytest.raises(PermissionError):
        move(Item("R5", "low", "agent:p"), CPA, "signed", t=0)


def test_signals_flag_planted_patterns():
    log = []
    for who, secs, appr, caught in (("A", 1200, 0.92, 0.95),
                                    ("B", 10, 0.92, 0.95),
                                    ("C", 1200, 0.99, 0.30)):
        for i in range(200):
            seeded = i % 10 == 0
            dec = "approve" if (i % 100) < appr * 100 else "reject"
            log.append({"reviewer": who, "seconds": secs,
                        "decision": dec, "seeded": seeded,
                        "caught": seeded and (i // 10) % 20 < caught * 20})
    s = stamp_signals(log)
    assert s["A"]["flags"] == []
    assert "fast" in s["B"]["flags"]
    assert set(s["C"]["flags"]) == {"approve_high", "missed_seeds"}


def test_canary_maths():
    e = estimate(9, 10)
    assert e["lo"] < 0.9 < e["hi"]
    assert seeds_for_width(0.9, 0.05) > seeds_for_width(0.9, 0.10)
    d = detect_drop(0.9, 0.7, 35, trials=500)
    assert d["power"] > 0.8 and d["false_alarm"] < 0.1
