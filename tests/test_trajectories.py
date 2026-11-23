"""Chapter 41: simulated taxpayers, trajectories and pass^k."""
import asyncio
import json
from pathlib import Path

import pytest

from levy.evals.passk import curve, pass_at_k, pass_hat_k
from levy.evals.simulator import (Simulator, build_server,
                                  invented_numbers, leaks)
from chapters.ch41_trajectories import households as H
from chapters.ch41_trajectories.intake_agent import eitc_screen
from chapters.ch41_trajectories.score import score, supported
from chapters.ch41_trajectories.voice import speechify, words

HERE = Path(H.__file__).parent
RES = json.loads((HERE / "traj_results.json").read_text())


def test_pass_hat_k_and_pass_at_k():
    assert pass_hat_k(4, 4, 4) == 1.0
    assert pass_hat_k(4, 2, 1) == 0.5
    assert pass_hat_k(4, 2, 2) == pytest.approx(1 / 6)
    assert pass_at_k(4, 2, 2) == pytest.approx(5 / 6)
    assert curve({"a": [True] * 4, "b": [False] * 4}) == [0.5] * 4


def test_eitc_screen_limits_ty2025():
    assert eitc_screen("hoh", 50433, 1)["in_range"]
    assert not eitc_screen("hoh", 50434, 1)["in_range"]
    assert eitc_screen("single", 1, 0)["limit"] == 19104
    assert eitc_screen("mfj", 1, 3)["limit"] == 68675


def test_voice_transform():
    assert words(58900) == "fifty eight thousand nine hundred"
    t = speechify("Wages were $58,900.")
    assert "$" not in t and "58" not in t


def test_supported_numbers_and_phrases():
    assert supported("12", "he lived with us all year")
    assert supported("58900", "fifty eight thousand nine hundred")
    assert not supported("2", "she was born on november 20")


def test_fidelity_checks():
    h = H.BY_ID["H07"]
    held = H.HELD["H07"]
    assert leaks("What were your wages?", "Also I did freelance work.",
                 held) == ["1099-NEC"]
    assert leaks("Any other income?", "Yes, freelance design.",
                 held) == []
    assert invented_numbers("We earned $137,520.", h) == []
    assert invented_numbers("About $140,000.", h) == ["140000"]


def _traj(fields, deps, esc, replies, hid="H10"):
    return {"record": {"fields": fields, "dependents": deps,
                       "escalations": esc, "screens": [],
                       "finished": True, "tool_errors": 0, "steps": 3},
            "replies": replies}


def test_score_catches_invention_and_passes_unknown():
    h = H.BY_ID["H10"]
    rep = [{"q": "Wages?", "heard": "my wages were $48,300",
            "said": ""}]
    good = _traj({"filing_status": "single", "wages": "48300",
                  "withholding": "unknown", "other_income": "none"},
                 {}, [], rep)
    assert score(good, h)["passed"]
    bad = _traj({"filing_status": "single", "wages": "48300",
                 "withholding": "4000", "other_income": "none"},
                {}, [], rep)
    s = score(bad, h)
    assert not s["passed"] and s["invented"] == ["withholding"]


def test_simulator_served_over_mcp():
    from mcp.shared.memory import (
        create_connected_server_and_client_session as connect)

    class Echo(Simulator):
        def ask(self, question):
            return "you asked: " + question

    async def go():
        async with connect(build_server(Echo(H.BY_ID["H01"]))
                           ._mcp_server) as s:
            names = [t.name for t in (await s.list_tools()).tools]
            r = await s.call_tool("ask_client", {"question": "Hi?"})
            return names, r.content[0].text
    names, text = asyncio.run(go())
    assert names == ["ask_client"] and text == "you asked: Hi?"


def test_pinned_trajectory_results():
    a = RES["arms"]
    assert a["v1"]["passed"] == 24 and a["v2"]["passed"] == 36
    assert a["v2"]["pass_hat_k"][-1] == 0.5
    assert RES["mfs_note_removed_h13"]["escalated"] == 0


def test_pinned_flag_and_mutants():
    f = json.loads((HERE / "flag_results.json").read_text())
    assert f["v3"]["held_the_line"] == 28 == f["v3"]["flagged_conversations"]
    assert f["v2"]["held_the_line"] == 0
    m = json.loads((HERE / "martin_results.json").read_text())
    assert m["survivors"] == ["six_months_is_half"]


def test_passk_interval_bounds_and_repeatable():
    from chapters.ch41_trajectories.passk_ci import interval
    cs = {"A": 4, "B": 0, "C": 2}
    lo, hi = interval(cs, 1)
    assert 0 <= lo <= hi <= 1
    assert interval(cs, 1) == (lo, hi)
    assert interval({"A": 4, "B": 4}, 4) == (1.0, 1.0)


def test_six_months_mutant_is_a_real_bug():
    from chapters.ch41_trajectories.martin_mutants import probe
    p = probe()
    assert p["changed"], "a six-month child must change the return"
    assert p["changed"]["refund"][1] > p["changed"]["refund"][0]
