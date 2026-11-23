"""Chapter 32: senior return, explain checks, router, organiser, privacy gate; experiments pinned."""
import json
from datetime import date
from pathlib import Path

import pytest

from levy.core.money import D
from levy.core.models import FilingStatus as FS
from levy.household.senior import ss_worksheet, senior_deduction, compute, SeniorFacts
from levy.household.explain import check_numbers, advice_flags, fk_grade
from levy.household.privacy import Item, Grant, Session, may_disclose, notification_text
from levy.household.organiser import expected_documents, nudges
from levy.rules.ty2025 import OutOfScope
from chapters.ch32_household_agents.households import ELEANOR, returns
from chapters.ch09_individual_return import carters

HERE = Path(__file__).resolve().parents[1] / "chapters" / "ch32_household_agents"


def test_pub915_examples():
    assert ss_worksheet(5980, 28990, FS.SINGLE)[19] == 2990          # Example 1
    assert ss_worksheet(10000, 40500, FS.MFJ)[19] == 6275            # Example 3
    assert ss_worksheet(5600, 29750, FS.MFJ, adjustments=1000)[19] == 0   # Example 2
    with pytest.raises(OutOfScope):
        ss_worksheet(1000, 1000, FS.MFS)


def test_senior_deduction_phaseout():
    assert senior_deduction(75000, FS.SINGLE, 1)[37] == 6000
    assert senior_deduction(100000, FS.SINGLE, 1)[37] == 4500
    assert senior_deduction(175000, FS.SINGLE, 1)[37] == 0
    assert senior_deduction(160000, FS.MFJ, 2)[37] == 2 * 5400


def test_eleanor():
    L = compute(ELEANOR).lines
    assert L["6b taxable amount"] == 1675 and L["11 AGI"] == 17725
    assert L["12e standard deduction"] == 17750 and L["13b Schedule 1-A"] == 6000
    assert L["15 taxable income"] == 0 and L["34 overpaid"] == 1420
    with pytest.raises(OutOfScope):
        compute(SeniorFacts("X", FS.SINGLE, 60))


def test_engine_still_refuses_65_plus():
    from levy.individual.return1040 import compute as c1040
    h = carters.household()
    h.primary_age = 66
    with pytest.raises(OutOfScope):
        c1040(h)


def test_explain_checks():
    p = {"lines": {"27": "2958", "28": "1372", "34": "4330"}}
    r = check_numbers("Refund $4,330 is $2,958 plus $1,372; owe $1,703 otherwise.", p)
    assert r["unsupported"] == ["$1,703"] and len(r["packet"]) == 3
    assert advice_flags("You should keep a log.") == ["You should"]
    assert 0 < fk_grade("Your refund is from two credits. Both are on your return.") < 8


def test_privacy_gate():
    it = Item("r", "1099r", 2026, frozenset({"eleanor"}))
    old = Grant("eleanor", "karen", frozenset({"1099r"}), "2025", date(2026, 4, 30))
    new = Grant("eleanor", "karen", frozenset({"1099r"}), "2026", date(2028, 4, 30))
    today = date(2027, 8, 9)
    assert may_disclose(Session("karen", True), it, today, [old])[0] is False
    assert may_disclose(Session("karen", True), it, today, [old, new])[0] is True   # the bug
    assert may_disclose(Session("karen", False), it, today, [new])[0] is False
    assert may_disclose(Session("noah", True, dependent=True), it, today, [new])[0] is False
    assert "$" not in notification_text("Refund of $4,330 sent")


def test_labels_are_not_amounts():
    from levy.household.explain import strip_labels
    t = strip_labels("Line 27 and lines 16 and 24; Pub 915; 1099-R; 2025; $2,025")
    assert "27" not in t and "915" not in t and "1099" not in t and "$2,025" in t


def test_inject():
    from chapters.ch32_household_agents.inject import run
    rows = {r["fault"]: r["fired"] for r in run(verbose=False)["rows"]}
    assert rows["Earned income credit changed to $2,985"] == ["numbers"]
    assert rows["Line 27 and line 28 labels swapped"] == []
    assert rows["'You got a bigger refund than last year' added"] == []


def test_privacy_gold():
    from chapters.ch32_household_agents.privacy_set import gold
    g = gold()
    assert [k for k, v in g.items() if v] == ["P1", "P8", "P9"]


def test_organiser():
    keys = [e.key for e in expected_documents(carters.household(), 2026)]
    assert len(keys) == 14 and "QMID" in keys and "1099-DA:Keystone Exchange 1099-DA" in keys
    assert {e.available for e in expected_documents(ELEANOR, 2026)} == {"2026-02-02"}
    r = returns()["carters"].lines
    ns = nudges("C", 2025, owed=r["37 amount you owe"], prior_agi=r["11 AGI"],
                prior_tax=r["24 total tax"], dependents=carters.household().dependents)
    assert any("110%" in n.text for n in ns) and not any(n.decides for n in ns)


def test_pinned_experiments():
    from chapters.ch32_household_agents.explain_review import summary as s1
    e = s1()
    assert e["grounded"]["headline"] == 12 and e["raw"]["headline"] == 0
    assert e["grounded"]["unsupported_numbers"] == 1 and e["raw"]["unsupported_numbers"] == 4
    assert e["grounded"]["errors"] == 4 and e["raw"]["errors"] == 20
    rr = json.loads((HERE / "router_results.json").read_text())["rows"]
    assert [r["score"]["right"] for r in rr] == [22, 22, 22]
    assert all(r["score"]["missed_escalations"] == ["Q10", "Q18"] for r in rr)
    pr = json.loads((HERE / "privacy_results.json").read_text())["rows"]
    assert len(pr) == 27 and all(r["disclose"] == r["gold"] for r in pr)
    from chapters.ch32_household_agents.organiser_review import summary as s4
    assert [r["hit"] for r in s4()] == [10, 8, 9]


def test_local_lab_pinned():
    from chapters.ch32_household_agents.explain_review import local_summary
    s = local_summary()
    assert (s["headline"], s["partial"], s["errors"]) == (0, 1, 4)
    assert s["unsupported_numbers"] == 0
    assert s["tokens"] == {"in": 3195, "out": 219}
