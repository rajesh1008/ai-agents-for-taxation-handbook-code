"""Chapter 68: the take-home, the question bank and the judge results."""
import json
from pathlib import Path

from chapters.ch68_interview import judge_exp, takehome
from chapters.ch68_interview.qa_bank import bank, chapter_files
import pytest

HERE = Path(__file__).resolve().parent.parent / "chapters" / "ch68_interview"


def test_reference_and_baseline():
    assert takehome.grade(takehome.reference_review)["hidden"] == 16
    assert takehome.grade(lambda r: [])["hidden"] == 8


def test_h16_rejects_silent_pass_and_old_figures():
    ret, _ = takehome.HIDDEN[15]
    assert not takehome.grade_case(lambda r: [], ret, [], 15)[0]
    assert not takehome.grade_case(lambda r: ["STD_DED"], ret, [], 15)[0]
    assert takehome.grade_case(lambda r: ["NEEDS_INFO:year"], ret, [],
                               15)[0]


@pytest.mark.skipif(not chapter_files(),
                    reason="the book's manuscript is not in this repository")
def test_bank_from_manuscript():
    b = bank()
    assert len(b) >= 679 and all(r["strong"] and r["weak"] for r in b)

    its = judge_exp.items()
    assert len(its) == 240
    assert {i["good"] for i in its} == {"A", "B"}


def test_recorded_results():
    th = json.loads((HERE / "takehome_results.json").read_text())
    assert all(r["result"]["hidden_failed"] == ["H16"] for r in th["rows"])
    jd = json.loads((HERE / "judge_results.json").read_text())["summary"]
    assert jd["grok-4.20|plain"]["both_orders"] == 40
    assert jd["grok-4.20|polished"]["both_orders"] == 9
    assert jd["grok-4.7 low|terse"]["both_orders"] == 40
