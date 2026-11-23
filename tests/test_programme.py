"""Chapter 67: discovery, pilot selection and the business case."""
import json
from pathlib import Path

from chapters.ch67_programme import adjudicate, case_exp, pilot_exp
from chapters.ch67_programme.discovery import PLANTED
from chapters.ch67_programme.pilots import CANDIDATES, eligible

HERE = Path(__file__).resolve().parent.parent / "chapters" / "ch67_programme"


def test_blocked_candidates_are_never_eligible():
    for c in CANDIDATES:
        if c.blockers:
            assert not eligible(c)["unblocked"], c.op.id


def test_workshop_pick_and_ranking():
    assert pilot_exp.pick(CANDIDATES).op.id == "P02"
    out = pilot_exp.main(draws=2000, write=False)
    assert set(out["p_first"]) <= {"P01", "P02", "P03", "P04", "P05"}


def test_hours_alone_do_not_pay_back():
    s = case_exp.summary()
    assert s["payback_month"] is None
    assert s["fte"] < s["cfo_target_fte"]
    both = dict(case_exp.ASSUME, fee=0.5, avoided_hire_from=13)
    assert case_exp.summary(both)["payback_month"] == 25


def test_keywords_cannot_separate_models_but_judgement_can():
    d = json.loads((HERE / "discovery_results.json").read_text())
    assert all(len(r["keyword_hits"]) >= 13 for r in d["rows"])
    passed = {(r["model"], r["sample"]): r["passed"]
              for r in adjudicate.table()}
    assert max(v for (m, _), v in passed.items() if m == "grok-4.20") < \
        min(v for (m, _), v in passed.items() if m == "grok-4.7 low")
    assert adjudicate.check_against_results()
    assert len(PLANTED) == 14
