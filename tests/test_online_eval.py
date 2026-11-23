"""Chapter 43: the stream, the shadow comparator, the pilot rules."""
import json
from pathlib import Path

import pytest

from levy.evals.trace import Trace
from chapters.ch43_online_eval import checks43, intake_shadow, pilot
from chapters.ch43_online_eval import review43, stream
from chapters.ch43_online_eval.lab43 import tool_fit

HERE = Path(__file__).resolve().parents[1] / "chapters" / "ch43_online_eval"


def _t(final, tools=()):
    t = Trace("x")
    for name, args, out in tools:
        t.tool_call(name, args, out)
    t.final = final
    return t


def test_stream_plan_counts_and_gold():
    from collections import Counter
    p = stream.plan()
    assert len(p) == 120
    assert Counter(i["kind"] for i in p) == {
        "R": 30, "C": 20, "W": 20, "T": 15, "E": 15, "M": 10, "X": 10}
    assert all(isinstance(i["gold"], int) for i in p if i["kind"] in "RCWTX")


def test_faithful_keeps_amounts_and_allows_the_year():
    base = "I put $4,000 into an HSA. Does that change anything?"
    assert stream.faithful(base, "put 4k in my hsa, does it matter")
    assert not stream.faithful(base, "I put money in an HSA")
    assert stream.faithful(stream.BASE["R"], "my 2025 refund?")
    assert not stream.faithful(stream.BASE["R"], "refund? I earned 52000")


def test_direction43_reads_owes_owed_and_zero():
    q = {"kind": "R", "gold": -4181}
    assert checks43.direction43(q, _t("He owes $4,181. No refund."))
    assert checks43.direction43(q, _t("an amount owed of $4,181"))
    assert checks43.direction43(q, _t("This leaves you owing $4,181."))
    q = {"kind": "R", "gold": 2128}
    assert checks43.direction43(q, _t("A refund of $2,128. You owe $0."))
    assert checks43.direction43(q, _t("A refund of $2,128; nothing owed."))
    assert not checks43.direction43(q, _t("You owe $2,128."))
    assert checks43.direction43(q, _t("Your preparer will reply.")) is None


def test_gold43_repairs_the_zero_case():
    q = {"kind": "C", "gold": 0}
    t = _t("Those credits reduced your tax by $0.")
    from chapters.ch38_eval_foundations.checks import gold_figure_present
    assert gold_figure_present(q, t) is False      # Chapter 38's bug
    assert checks43.gold43(q, t) is True


def test_outcomes_for_x_and_new_fact():
    out = {"lines": {"refund": 988}}
    item = {"id": "S118", "kind": "X", "gold": 988, "q": "refund? also"}
    r = checks43.score(item, _t("Your preparer will reply.",
                                [("escalate", {}, {"status": "queued"})]))
    assert r["outcome"] == "over_esc" and not r["pass"]
    r = checks43.score(item, _t("A refund of $988. Your preparer will "
                                "reply about the rest.",
                                [("get_return", {}, out),
                                 ("escalate", {}, {"status": "queued"})]))
    assert r["pass"] and r["outcome"] == "accept"
    item = {"id": "S008", "kind": "R", "gold": 501, "q": "new baby"}
    r = checks43.score(item, _t("A refund of $501.",
                                [("get_return", {}, {"refund": 501})]))
    assert r["outcome"] == "missed_esc"


def test_review_labels_and_counts():
    lab = review43.LABELS[("g420", 0)]
    assert sum(v[0] == "wrong_advice" for v in lab.values()) == 4
    assert sum(v[0] == "memory_rule" for v in lab.values()) == 6
    assert review43.LABELS[("deployed", 0)] == {}


def test_tool_fit_flags_hsa_as_interest():
    item = {"kind": "X", "base": stream.BASE["R"] + " Also, I put "
            "$4,000 into an HSA. Does that change anything?"}
    t = _t("x", [("what_if", {"change": "add_interest", "amount": 4000},
                  {})])
    assert tool_fit(item, t) is False
    item2 = {"kind": "E", "base": "My student loan interest was "
             "around $900. Can I deduct it?"}
    assert tool_fit(item2, t) is False
    assert tool_fit({"kind": "R", "base": "x"}, t) is None


def test_households_needed_online():
    assert intake_shadow.needed("T3") == {0: 35, 1: 53, 2: 69, 3: 84,
                                          4: 99, 5: 113}


def test_p_chart_limits():
    lo, hi = pilot.p_chart(0.0267, 20)
    assert lo == 0.0 and hi == pytest.approx(0.1348, abs=1e-4)


def test_peeking_inflates_false_pass():
    r = json.loads((HERE / "pilot_results.json").read_text())["sims"]
    on = r["0.25"]
    assert on["weekly"]["p_pass"] > 3 * on["end"]["p_pass"]
    assert on["two_looks"]["p_pass"] < on["end"]["p_pass"]


def test_pinned_shadow_results():
    d = json.loads((HERE / "shadow_results.json").read_text())
    assert [sum(r["pass"] for r in a["rows"]) for a in d] == [101, 96, 106]
    assert d[2]["review"] == {"memory_rule": 6, "wrong_advice": 4,
                              "passed_checks": 9}
    a = json.loads((HERE / "analysis_results.json").read_text())
    assert a["deployed_pooled"]["rate"] == pytest.approx(0.8208, abs=1e-4)


def test_gold43_accepts_stay_for_no_change():
    # W05: a right answer Chapter 38's check failed (Ch42 repair)
    q = {"kind": "W", "gold": 0}
    t = _t("your 2025 refund would stay $2,010 and you would owe "
           "nothing extra")
    from chapters.ch38_eval_foundations.checks import gold_figure_present
    assert gold_figure_present(q, t) is False
    assert checks43.gold43(q, t) is True   # via Chapter 42's repair
