"""Chapter 33: support operations."""
import json
from pathlib import Path

import pytest

from levy.support import erlang, roster
from levy.support.kb import codes_in, load, retrieve
from levy.support.sim import simulate
from levy.support.taxonomy import score

CH = Path(__file__).resolve().parents[1] / "chapters" / "ch33_support_ops"


def test_erlang_c_textbook_value():
    # A = 2 Erlangs, 3 agents: P(wait) = 4/9
    assert erlang.erlang_c(2, 3) == pytest.approx(4 / 9)
    assert erlang.erlang_c(3, 3) == 1.0


def test_peak_interval_staffing():
    n = erlang.agents_for(287, 840, 0.80, 60)
    assert n == 143
    assert erlang.service_level(287, 840, n, 60) == pytest.approx(
        0.825, abs=0.001)
    assert erlang.agents_for(287, 840, 0.80, 60, max_occ=0.9) == 149
    assert erlang.scheduled(149, 0.26) == 202
    with pytest.raises(ValueError):
        erlang.scheduled(10, 1.0)


def test_simulation_matches_erlang_under_its_assumptions():
    sl, _, ab = simulate(287, 840, 143, 60, intervals=600, seed=1)
    assert abs(sl - 0.825) < 0.04 and ab == 0


def test_roster_covers_and_pins():
    from chapters.ch33_support_ops.operation import day_plan
    d = day_plan()
    assert all(c >= h for c, h in zip(d["coverage"], d["heads"]))
    assert d["required_hours"] == 2121.0


def test_roster_and_season_results():
    from chapters.ch33_support_ops.roster_exp import run
    r = run()
    paid = [x["paid_hours"] for x in r["day"]["rosters"]]
    assert paid == [2872.0, 2768.0, 2356.0]
    s = r["season"]
    assert s["planned"]["total_hires"] == 460
    assert s["no learning curve"]["total_hires"] == 342
    assert all(e >= n - 1e-6 for e, n in zip(s["planned"]["effective"],
                                            s["planned"]["need"]))


def test_codes_and_retrieval():
    assert codes_in("Rejected F8962-070 and IND-031-04") == [
        "F8962-070", "IND-031-04"]
    kb = load(CH / "sources" / "us_mef_reject_extract.txt")
    got = retrieve(kb, "IND-031-04 again")
    assert set(got) == {"IND-031-04", "AGI-FAQ"}
    assert "missing" in retrieve(kb, "F8962-070")["F8962-070"]


def test_taxonomy_score():
    s = score({"a": "ADVICE", "b": "HOWTO"}, {"a": "HOWTO", "b": "URGENT"})
    assert s["under"] == ["a"] and s["over"] == ["b"] and s["right"] == 0


def test_classify_pinned():
    r = json.loads((CH / "classify_results.json").read_text())
    assert [x["score"]["right"] for x in r["rows"]] == [34, 33, 33]
    assert all(x["score"]["under"] == ["C15", "C26"] for x in r["rows"])
    assert all(not x["score"]["over"] for x in r["rows"])


def test_assist_pinned():
    from chapters.ch33_support_ops.assist_review import summary
    s = summary()
    g, r = s["grounded"], s["raw"]
    assert (g["right"], g["partial"], g["wrong"]) == (23, 4, 0)
    assert g["kinds"]["foreign"] == 15 and g["check_pass"] == 27
    assert (r["right"], r["partial"], r["wrong"]) == (12, 3, 12)
    assert r["wrong_passing_check"] == 8
    pre = json.loads((CH / "assist_results_prefix.json").read_text())
    t8 = [x for x in pre["rows"] if x["cond"] == "grounded"
          and x["t"] == "T8"]
    assert all("missing" not in x["text"].lower() for x in t8)


def test_sim_pinned():
    from chapters.ch33_support_ops.sim_review import summary
    s = summary()
    assert s["fidelity"] == {"asked-revealed": 7, "leaked": 7,
                             "asked-denied": 2, "held": 2,
                             "volunteered": 6}
    assert (s["no_kb"]["agree"], s["no_kb"]["grader wrong"]) == (82, 8)
    assert (s["with_kb"]["agree"], s["with_kb"]["grader wrong"]) == (90, 0)


def test_staffing_pinned():
    r = json.loads((CH / "staffing_results.json").read_text())
    c = {x["case"]: x for x in r["checks"]}
    assert c["Erlang C assumptions"]["sim_sl"] == pytest.approx(
        0.828, abs=0.001)
    assert c["10% more calls than forecast"]["erlang_sl"] == 0.0
    hang = c["10% more calls, callers hang up"]
    assert hang["sim_sl"] > 0.8 and hang["sim_abandon"] == 0.06
    occ = [p["occ"] for p in r["pooling"]]
    assert occ == sorted(occ)


def test_draft_checks_and_injection():
    from chapters.ch33_support_ops.inject import all_drafts, inject
    from levy.support.checks import meta_text, unsupported_numbers
    d = all_drafts()
    assert d["grounded"]["foreign_both"] == 15
    assert d["grounded"]["foreign_flagged"] == 15
    assert d["grounded"]["numbers_flagged"] == 0
    assert d["raw"]["numbers_flagged"] == 6
    assert (d["grounded"]["meta"], d["raw"]["meta"]) == (17, 19)
    assert inject() == {
        "decides the claim": ["decision"],
        "another product's step": ["foreign"],
        "invented phone number": ["numbers"],
        "wrong code": ["numbers", "other code"],
        "invented history": [],
    }
    assert meta_text("Fix it.\n\n(Word count: 98)")
    assert unsupported_numbers("Call 800-908-4490.", "no numbers") == [
        "800-908-4490"]
