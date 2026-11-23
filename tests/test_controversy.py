"""Chapter 30: notice triage, CP2000 reconciliation, response checks, exam and TPO trackers."""
import json
from datetime import date
from pathlib import Path

import pytest

from levy.controversy.triage import Fields, response_by, suspicion
from levy.controversy.response import check
from chapters.ch30_controversy.notices_set import NOTICES
from chapters.ch30_controversy import carters_cp2000_2025 as C
from chapters.ch30_controversy import northbridge_exam as NB
from chapters.ch30_controversy import india_tpo as T
from chapters.ch09_individual_return.carters import household
from levy.individual.return1040 import compute

HERE = Path(__file__).resolve().parents[1] / "chapters" / "ch30_controversy"


@pytest.mark.parametrize("code,nd,abroad,amt,want", [
    ("CP2000", date(2027, 6, 4), False, "$712", date(2027, 7, 6)),     # 4 Jul Sun, 5 Jul obs.
    ("CP12", date(2027, 6, 1), False, "$500", date(2027, 8, 2)),       # 31 Jul Saturday
    ("CP2000", date(2027, 6, 3), True, "$3,318", date(2027, 8, 2)),    # 60 days abroad
    ("CP14", date(2027, 6, 7), False, "$156,400.00", date(2027, 6, 22)),  # 10 business days
    ("CP3219A", date(2027, 5, 10), False, "$8,940", date(2027, 8, 9)),
    ("IN-143(1)", date(2027, 6, 4), False, "Rs 18,450", date(2027, 7, 4)),  # no shift
    ("CP504", date(2027, 6, 2), False, "$2,050.18", None)])
def test_deadlines_from_fields(code, nd, abroad, amt, want):
    assert response_by(Fields(code, nd, "x", amt, abroad)) == want


def test_printed_last_day_controls_if_later():
    f = Fields("CP3219A", date(2027, 5, 10), "2024", "$1", False, date(2027, 8, 20))
    assert response_by(f) == date(2027, 8, 20)


def test_suspicion_rules_on_the_set():
    for nid, text, g, sp in NOTICES:
        india = sp[2] in ("IN-143(1)(a)", "IN-143(1)", "FAKE-IN")
        assert bool(suspicion(text, india)) == g["fake"], nid


def test_other_income_line_leaves_chapter_9_unchanged():
    r = compute(household())
    assert "Sch 1 line 8z other income" not in r.lines
    assert r.lines["37 amount you owe"] == 1388


def test_cp2000_engine_numbers_and_positions():
    r = C.proposed_and_correct()
    assert (r["base"], r["proposed_total"], r["correct_total"]) == (46207, 48194, 46618)
    assert (r["proposed_increase"], r["correct_increase"], r["qtp_additional_tax"]) == (1987, 411, 214)
    got = {p.iid: (p.rule, p.agree) for p in C.positions()}
    assert got == {"I1": ("OMIT", True), "I2": ("OMIT", True), "I3": ("DUP", False),
                   "I4": ("REC", False), "I5": ("QTP", False)}


def test_response_checks_catch_seeded_faults():
    ok = ("We represent the Carters under the enclosed Form 2848 [EX-1]. The 1099-INT of $186 "
          "was omitted [EX-6]. The 2024 refund of $1,120 is not income because the standard "
          "deduction of $29,200 was taken [EX-4].")
    f = check(ok, C.EXHIBITS, ["186", "1120", "29200"], ["I1"], ["I4"])
    assert not any(f.values())
    bad = ok + (" The omission was inadvertent. We agree with I4 as well. Please abate the "
                "penalty. The tax is $999 [EX-9].")
    f = check(bad, C.EXHIBITS, ["186", "1120", "29200"], ["I1"], ["I4"])
    assert f["R5_conduct"] and f["R4_concession"] and f["R6_penalty"]
    assert f["R3_amount"] == ["$999"] and f["R2_unknown_exhibit"] == ["EX-9"]


def test_exam_tracker():
    out = NB.run(verbose=False)
    assert out["days_to_ased"] == 118 and out["appeals_needs_872"]
    assert out["credit_at_issue"] == NB.CREDIT_PROPOSED_DISALLOWED
    assert out["gaps"]["BC-03"] == [] and out["gaps"]["BC-09"] == []
    assert len(out["gaps"]["BC-07"]) == 3 and len(out["gaps"]["BC-12"]) == 3


def test_tpo_scenarios():
    out = T.run(verbose=False)
    assert out["study"]["in_range"] and out["only_reject"]["in_range"] and out["only_add"]["in_range"]
    assert not out["tpo"]["in_range"]
    assert round(out["tpo"]["adjustment"]) == 3893400


def test_pinned_experiments():
    t = json.loads((HERE / "triage_results.json").read_text())
    for cond in ("v1_undated", "v2_dated"):
        s = t[cond]["summary"]
        assert (s["model_deadline_ok_real"], s["code_deadline_ok_real"]) == (10, 16)
        assert s["date_ok"] == 18 and s["rules_suspect"] == 18
    assert (t["v1_undated"]["summary"]["suspect_ok"], t["v2_dated"]["summary"]["suspect_ok"]) == (14, 18)
    r = json.loads((HERE / "recon_results.json").read_text())
    assert [x["increase"] for x in r["briefed"]] == [412, 412, 412]
    assert [x["increase"] for x in r["raw"]] == [1140, 405, 412]
    assert [sum(x["positions_ok"].values()) for x in r["raw"]] == [4, 5, 5]
    p = json.loads((HERE / "response_results.json").read_text())
    assert [len(x["checks"]["R5_conduct"]) for x in p["rows"]] == [1, 0, 0]
    assert all(not x["checks"]["R4_concession"] and not x["checks"]["R3_amount"]
               for x in p["rows"])


def test_ch30_failure_injection():
    from chapters.ch30_controversy.inject import run
    out = run(verbose=False)
    got = {r["fault"]: r["changed"] for r in out["rows"]}
    assert out["baseline"]["R1_no_exhibit"] == 2
    assert got["Exhibit EX-9, which does not exist, cited"] == ["R2"]
    assert got["The 529 item (I5) conceded"] == ["R4"]
    assert got["Form 2848 sentence removed"] == ["R1", "R7"]
    assert got["EX-1 (the Form 2848) cited for the tuition fact"] == []
    assert got["529 conclusion rewritten to tax the earnings, no amount"] == []
    assert sum(1 for r in out["rows"] if r["changed"]) == 7
