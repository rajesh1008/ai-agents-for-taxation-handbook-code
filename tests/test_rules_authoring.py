"""The authoring checks, and reference drafts proving each task's tests are right."""
import json
from datetime import date

import pytest

from chapters.ch18_rules_as_code.draft_rules import TASKS
from levy.rules.authoring import ReviewGate, check

I = lambda n: {"input": n}
N = lambda v: {"num": str(v)}
op = lambda o, *a, **k: dict({"op": o, "args": list(a)}, **k)

CTC_REF = op("max", N(0), op("sub", I("credit"), op("mul", N(50), op("ceil", op(
    "div", op("max", N(0), op("sub", I("magi"), op("if", op(
        "cmp", I("status"), {"text": "mfj"}, cmp="=="), N(400000), N(200000)))),
    N(1000))))))
REF = {
    "credit_after_phaseout": CTC_REF,
    "dependent_standard_deduction": op("min", I("basic"), op(
        "max", N(1350), op("add", I("earned"), N(450)))),
    "additional_standard_deduction_2026": op("mul", I("boxes"), op(
        "if", I("unmarried"), N(2050), N(1650))),
    "salt_applicable_limitation_2026": op("max", N(10000), op(
        "sub", N(40400), op("mul", N("0.30"), op("max", N(0), op(
            "sub", I("magi"), N(505000)))))),
    "indiana_exemptions": op("add", N(1000), op("if", I("spouse"), N(1000), N(0)),
                             op("mul", I("dependents"), N(1000)),
                             op("mul", I("additional"), N(1500))),
    "must_register": op("any", op("cmp", I("turnover12m"), N(90000), cmp=">"),
                        op("cmp", I("next30"), N(90000), cmp=">")),
    "cgst": op("if", op("cmp", I("supplier_state"), I("place_of_supply"), cmp="=="),
               op("mul", I("value"), op("div", I("rate"), N(2))), N(0)),
}


@pytest.mark.parametrize("rule,cond,task", TASKS)
def test_reference_draft_passes_the_advance_tests(rule, cond, task):
    chk, _ = check(task, json.dumps(REF[task.name]))
    assert chk.ok, chk.error


def test_statute_only_threshold_fails_ctc_tests():
    # what a faithful reading of 24(b)(2) alone produces: $110,000 / $75,000
    wrong = json.dumps(op("max", N(0), op("sub", I("credit"), op("mul", N(50), op(
        "ceil", op("div", op("max", N(0), op("sub", I("magi"), op("if", op(
            "cmp", I("status"), {"text": "mfj"}, cmp="=="), N(110000), N(75000)))),
            N(1000)))))))
    chk, _ = check(TASKS[0][2], wrong)
    assert not chk.ok and chk.passed < chk.total


def test_unlisted_input_refused():
    chk, _ = check(TASKS[2][2], json.dumps(op("add", I("basic"), I("age"))))
    assert chk.parsed and not chk.inputs_ok


def test_disallowed_operation_refused():
    chk, _ = check(TASKS[2][2], json.dumps({"op": "exec", "args": []}))
    assert not chk.parsed


def test_prose_around_json_and_think_tags_tolerated():
    text = "<think>hmm</think>Here it is:\n```json\n" + json.dumps(REF["cgst"]) + "\n```"
    chk, _ = check(TASKS[-1][2], text)
    assert chk.ok


def test_gate_requires_passing_checks_and_reviewer():
    task = TASKS[-1][2]
    chk, expr = check(task, json.dumps(REF["cgst"]))
    gate = ReviewGate()
    with pytest.raises(ValueError):
        gate.accept(task, expr, chk, "qwen3-1.7b", "", date(2027, 1, 13))
    acc = gate.accept(task, expr, chk, "qwen3-1.7b", "R. Kulkarni", date(2027, 1, 13))
    assert "accepted by R. Kulkarni, 2027-01-13" in acc.source
    bad, _ = check(task, json.dumps(N(0)))
    with pytest.raises(ValueError):
        gate.accept(task, expr, bad, "qwen3-1.7b", "R. Kulkarni", date(2027, 1, 13))
