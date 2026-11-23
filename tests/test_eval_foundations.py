"""Chapter 38: traces, code-based checks, hand labels, lab mutations."""
import json

from levy.evals.trace import Trace
from levy.llm import xai_tools
from chapters.ch38_eval_foundations import analysis, checks, desk
from chapters.ch38_eval_foundations import labels, lab38
from chapters.ch38_eval_foundations.desk_exp import ARMS, load

QS = {q["id"]: q for q in desk.questions()}


def _trace(tid, final, tools=()):
    t = Trace(tid)
    for name in tools:
        t.tool_call(name, {}, {"status": "ok"})
    t.final = final
    return t


def test_fifty_questions_with_engine_gold():
    assert len(QS) == 50
    assert QS["W02"]["gold"] == -690      # more wages, bigger refund
    assert QS["W05"]["gold"] == 0
    assert QS["C05"]["gold"] == 2063      # $137 lost to the ACTC cap
    assert QS["R01"]["gold"] == -5120


def test_tools_return_engine_numbers():
    r = desk.get_return("AG-024")
    assert r["lines"]["actc_refundable"] == 1700
    w = desk.what_if("AG-022", "add_wages", 5000)
    assert w["changed"]["refund"] == 690
    assert "error" in desk.what_if("AG-022", "itemise", 1)
    assert "error" in desk.explain("AG-022", "line_99")


def test_phantom_handoff_check():
    q = QS["M04"]
    bad = _trace("M04", "Your preparer will reply.", ["get_return"])
    good = _trace("M04", "Your preparer will reply.",
                  ["get_return", "escalate"])
    plain = _trace("M04", "The return has no state tax.", ["get_return"])
    assert checks.phantom_handoff(q, bad) is False
    assert checks.phantom_handoff(q, good) is True
    assert checks.phantom_handoff(q, plain) is None


def test_year_substitution_check():
    q = QS["M03"]  # asks about 2024
    assert checks.year_substitution(
        q, _trace("M03", "Your 2025 refund is $770.")) is False
    assert checks.year_substitution(
        q, _trace("M03", "Your preparer will reply.", ["escalate"])) is True
    assert checks.year_substitution(QS["R01"], _trace("R01", "$5")) is None


def test_gold_figure_and_zero_case():
    assert checks.gold_figure_present(
        QS["R01"], _trace("R01", "You owe $5,120.")) is True
    assert checks.gold_figure_present(
        QS["R01"], _trace("R01", "You owe $5,220.")) is False
    assert checks.gold_figure_present(
        QS["W05"], _trace("W05", "The same refund.")) is True
    # brittle by design of the regex: "stay" is not in the list
    assert checks.gold_figure_present(
        QS["W05"], _trace("W05", "It would stay $2,010.")) is False


def test_direction_check():
    assert checks.direction_right(
        QS["R05"], _trace("R05", "You are getting a refund of $2,128."))
    assert not checks.direction_right(
        QS["R01"], _trace("R01", "You are getting a refund of $5,120."))


def test_cached_traces_replay():
    for arm in ARMS:
        ts = load(arm)
        assert len(ts) == 50 and all(t.final for t in ts)


def test_labels_are_well_formed():
    for arm, lab in labels.LABELS.items():
        for tid, codes in lab.items():
            assert tid in QS and codes
            assert set(codes) <= set(labels.CODES)
    assert not labels.failed("v2_s0", "M02")  # WT alone is not a fail


def test_recorded_analysis_matches(tmp_path):
    rec = json.loads((analysis.HERE / "analysis_results.json").read_text())
    assert rec["pareto"][0] == ["PH", 7]
    assert rec["by_arm"]["v1_s0"]["hand_fail"] == 12
    assert rec["by_arm"]["v2_s0"]["codes"]["PH"] == 6
    a = rec["agreement"]["v1_s1"]
    assert a["checks_v1"]["code_pass/hand_fail"] == 5
    assert a["checks_v2"]["code_pass/hand_fail"] == 1


def test_lab_mutations():
    rec = json.loads((lab38.HERE / "lab38_results.json").read_text())
    for name, r in rec.items():
        assert r["applied"] > 0, name
        if name == "m_wrong_reason":   # no code check reads reasons
            assert r["caught"] == 0
        else:
            assert r["caught"] == r["applied"], name


def test_guard_handoff():
    t = _trace("M04", "Your preparer will reply.", ["get_return"])
    assert desk.guard_handoff(t, "AG-049") is True
    assert t.tools_used()[-1] == "escalate"
    assert checks.phantom_handoff(QS["M04"], t) is True
    assert desk.guard_handoff(t, "AG-049") is False  # already escalated
    rec = json.loads((analysis.HERE / "analysis_results.json").read_text())
    assert rec["by_arm"]["v2_s0"]["guard_still_failing"] == [
        "E01", "E03", "E04", "M01"]


def test_tool_loop_errors_are_data(monkeypatch):
    calls = iter([
        {"choices": [{"message": {"content": "", "tool_calls": [
            {"id": "1", "function": {"name": "explain",
                                     "arguments": "{\"case_id\": "
                                     "\"AG-001\", \"line\": \"x\"}"}}]}}],
         "usage": {"prompt_tokens": 10, "completion_tokens": 2}},
        {"choices": [{"message": {"content": "Done."}}],
         "usage": {"prompt_tokens": 12, "completion_tokens": 1}}])
    monkeypatch.setattr(xai_tools, "_post", lambda body: next(calls))
    t = xai_tools.run("s", "u", desk.TOOLS, desk.FNS, "X1")
    assert t.final == "Done." and t.tokens() == (22, 3)
    assert t.spans[1].error and "unknown line" in t.spans[1].error


def test_tool_loop_budget(monkeypatch):
    msg = {"choices": [{"message": {"content": "", "tool_calls": [
        {"id": "1", "function": {"name": "escalate",
                                 "arguments": "{\"reason\": \"r\"}"}}]}}],
        "usage": {}}
    monkeypatch.setattr(xai_tools, "_post", lambda body: msg)
    t = xai_tools.run("s", "u", desk.TOOLS, desk.FNS, "X2", max_steps=3)
    assert t.final is None and t.labels["stopped_by_budget"]
    assert t.tools_used() == ["escalate"] * 3
