"""Chapter 39: gold sets, synthetic cases, agreement and the lab."""
import json
from datetime import date
from pathlib import Path

import pytest

from levy.evals.agreement import confusion, kappa, raw
from levy.evals.gold import GoldError, GoldRecord
from chapters.ch39_gold_sets import diff_exp, lab39, synth
from chapters.ch39_gold_sets.rubric_exp import verdict
from chapters.ch39_gold_sets.scope_exp import doc_type, nonempty

HERE = Path(diff_exp.__file__).parent


def test_case_ids_unique():
    cs = (synth.boundary_cases() + synth.interior_cases()
          + synth.rounding_cases())
    assert len(cs) == len({c["case_id"] for c in cs})


def test_boundary_set_reaches_edges():
    e = synth.edges(synth.boundary_cases())
    assert e["thresholds"] == 51 and e["both_sides_within_1"] == 50


def test_rounding_cases_sit_near_half():
    for c in synth.rounding_cases():
        field = ("actc_refundable" if "-AC" in c["case_id"] else "tax")
        frac = synth._exact(c, field) % 1
        assert 0.35 <= frac < 0.65, c["case_id"]


def test_two_implementations_agree_on_edges():
    assert diff_exp.compare(synth.boundary_cases()) == []


def test_oracle_differences_all_explained():
    pe = json.loads((HERE / "pe_oracle_ty2025.json").read_text())
    cases = json.loads((HERE / "oracle_cases.json").read_text())
    rows = diff_exp.oracle(cases, pe["cases"])
    assert rows and all(r["reason"] for r in rows)


def test_explain_refuses_a_real_gap():
    a = {"taxable_income": 50000}
    assert diff_exp.explain("tax", 6000, 5980, a, 20) is None
    assert diff_exp.explain("agi", 100, 98, a, 0) is None


def test_kappa_textbook_values():
    a = [1] * 20 + [1] * 5 + [0] * 10 + [0] * 15
    b = [1] * 20 + [0] * 5 + [1] * 10 + [0] * 15
    assert raw(a, b) == pytest.approx(0.7)
    assert kappa(a, b) == pytest.approx(0.4)
    assert kappa([0, 0, 0], [0, 0, 0]) == 1.0


def test_kappa_punishes_pass_everything():
    gold = [True] * 10 + [False] * 90
    lazy = [False] * 100
    assert raw(gold, lazy) == 0.9 and kappa(gold, lazy) == 0.0
    assert confusion(gold, lazy)["recall"] == 0.0


def _rec(**kw):
    r = GoldRecord("S-1", 2025, {"tax": 1193}, built_by="ana",
                   source="synthetic", **kw)
    return r


def test_gold_needs_two_agreeing_implementations():
    r = _rec(implementations={"engine": {"tax": 1193}})
    with pytest.raises(GoldError):
        r.review("ben")
    r.implementations["fact_graph"] = {"tax": 1193}
    r.review("ben")
    assert r.state == "reviewed" and not r.usable()


def test_ruling_settles_a_disagreement():
    r = _rec(implementations={"engine": {"tax": 1193},
                              "oracle": {"tax": 1192}})
    with pytest.raises(GoldError):
        r.review("ben")
    r.rulings["tax"] = "Tax Table midpoint applies; oracle is exact"
    r.review("ben")


def test_signing_rules():
    r = _rec(implementations={"a": {"tax": 1193}, "b": {"tax": 1193}})
    with pytest.raises(GoldError):
        r.sign("cara", "CPA", date(2027, 11, 15))   # not reviewed yet
    r.review("ben")
    with pytest.raises(GoldError):
        r.sign("ana", "CPA", date(2027, 11, 15))    # builder signs
    with pytest.raises(GoldError):
        r.sign("cara", "", date(2027, 11, 15))
    r.sign("cara", "CPA", date(2027, 11, 15))
    assert r.usable()
    r.retire("TY2025 superseded")
    assert not r.usable()
    with pytest.raises(GoldError):
        r.review("ben")


def test_lab_every_mutant_killed_by_some_set():
    res = json.loads((HERE / "lab39_results.json").read_text())
    for group in ("first", "held_out"):
        k = res["killed"][group]
        assert k["all_three"] == k["mutants"]
    assert res["killed"]["first"]["ashgrove51"] < 15


def test_mutants_are_undone():
    gold = lab39.run_all(synth.boundary_cases()[:20])
    with lab39.mutate(lab39.MUTANTS["std_deduction_pre_2025_law"]):
        pass
    assert lab39.run_all(synth.boundary_cases()[:20]) == gold


def test_verdict_parsing():
    assert verdict("PH applies.\nFAIL") is True
    assert verdict("No codes apply.\nPASS") is False
    assert verdict("PASS? FAIL") is True
    assert verdict("unclear") is None


def test_scope_helpers():
    assert doc_type("1099int_2.pdf") == "1099int"
    assert doc_type("remaining_data.json") == "remaining"
    assert not nonempty({"label": "Box 33A", "value": 0})
    assert nonempty({"x": {"label": "Name", "value": "Mrs Tests"}})
