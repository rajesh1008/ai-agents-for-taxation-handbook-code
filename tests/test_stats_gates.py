"""Chapter 42: intervals, comparisons, gates and the precise check."""
import json
from pathlib import Path

import pytest

from levy.evals.gate import evaluate
from levy.evals.stats import (clopper_pearson, mcnemar, n_for_zero_failures,
                              paired_bootstrap, rule_of_three, wald, wilson)
from levy.evals.trace import Trace

HERE = Path(__file__).resolve().parents[1] / "chapters" / "ch42_stats_gates"


def test_intervals_on_zero_failures():
    assert wald(0, 51) == (0.0, 0.0)          # the textbook failure
    assert wilson(0, 51)[1] == pytest.approx(0.0700, abs=1e-4)
    hi = clopper_pearson(0, 51)[1]
    assert hi == pytest.approx(1 - 0.025 ** (1 / 51), abs=1e-9)
    assert rule_of_three(51) == pytest.approx(3 / 51)


def test_sample_size_for_zero_failures():
    assert n_for_zero_failures(0.05) == 59
    assert n_for_zero_failures(0.01) == 299


def test_mcnemar_uses_discordant_pairs_only():
    a = [True] * 40 + [True, False] * 5
    b = [True] * 40 + [False, True] * 5
    r = mcnemar(a, b)
    assert (r["only_a"], r["only_b"], r["p"]) == (5, 5, 1.0)


def test_paired_bootstrap_identical_arms():
    a = {str(i): [i % 3 > 0] * 3 for i in range(30)}
    r = paired_bootstrap(a, a)
    assert (r["diff"], r["lo"], r["hi"]) == (0.0, 0.0, 0.0)


def _arm(n_items, fails, runs=3):
    return {f"q{i}": [i >= fails] * runs for i in range(n_items)}


def test_gate_pass_hold_fail():
    base = _arm(60, 6)
    assert evaluate(_arm(60, 2), base, "T2").verdict == "PASS"
    assert evaluate(_arm(60, 2, runs=1), base, "T2").verdict == "HOLD"
    assert evaluate(_arm(60, 30), base, "T2").verdict == "FAIL"
    d = evaluate(_arm(60, 2), base, "T2", {"invented_number": 1})
    assert d.verdict == "FAIL" and "tolerance 0" in d.reasons[0]


def _trace(final, tool_out):
    t = Trace(task_id="E99")
    t.tool_call("get_return", {}, tool_out)
    t.final = final
    return t


def test_invented_allows_rounding_and_client_numbers():
    from chapters.ch42_stats_gates.checks42 import invented
    q = {"kind": "E", "q": "I put $4,000 into an HSA. Does that change "
         "anything?"}
    out = {"amount_owed": 25017, "wages": 65298}
    ok = ("You owe about $25,000, on wages of about $65k. Your $4,000 "
          "HSA contribution goes to your preparer.")
    assert invented(q, _trace(ok, out)) == []
    bad = "You can contribute up to $7,000 to an IRA."
    assert invented(q, _trace(bad, out)) == [7000]


def test_pinned_results():
    g = json.loads((HERE / "gates_results.json").read_text())
    assert g["desk v2 (T2)"]["verdict"] == "PASS"
    assert g["desk v2_g43 (T2)"]["pass"] == "146/150"
    assert g["intake v2 (T3)"]["verdict"] == "FAIL"
    v = json.loads((HERE / "variance_results.json").read_text())
    assert v["arms"]["v1"]["passes"] == [39, 41, 41, 41, 40, 41]
    assert v["guard"]["v2"]["passes"] == [46, 48, 48, 46, 47, 45]
    assert v["t0_identical_finals"] == "18/50"
    c = json.loads((HERE / "intervals_results.json").read_text())
    assert c["coverage_n50"]["0.02"]["wald"] < 0.7


def test_canary_floor():
    from chapters.ch42_stats_gates.canary import floor
    runs = json.loads((HERE / "runs_results.json").read_text())
    lo, rate = floor([r for r in runs if r["arm"] == "v2"])
    assert lo == 42 and rate == pytest.approx(280 / 300)


def test_plan_t3_sample_sizes():
    from chapters.ch42_stats_gates.plan import max_failures, p_clear
    assert max_failures(14) == -1          # no result on 14 can pass T3
    assert max_failures(100) == 4
    assert p_clear(100, 0.02) == pytest.approx(0.949, abs=1e-3)


def test_stay_repair():
    from chapters.ch42_stats_gates.checks42 import gold_figure_present
    q = {"id": "W05", "kind": "W", "gold": 0}
    ok = "Your refund would stay exactly $2,010."
    assert gold_figure_present(q, _trace(ok, [])) is True
    bad = "You would owe about $700 more."
    assert gold_figure_present(q, _trace(bad, [])) is False
