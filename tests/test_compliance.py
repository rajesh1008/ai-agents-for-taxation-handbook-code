from datetime import date

from levy.compliance.access import Grant, Person, review
from levy.compliance.crosswalk import Control, reuse, uncovered
from levy.compliance.report import TOPICS, Report
from levy.compliance.retention import Record, past_due
from levy.compliance.safeguards import ELEMENTS, applicable
from levy.compliance.wisp import Plan, System, drift


def test_small_firm_exception_boundary():
    assert len(applicable(4999)) == len(ELEMENTS) - 4
    assert len(applicable(5000)) == len(ELEMENTS)
    assert "d2" not in applicable(4999)


def test_planned_control_does_not_cover():
    cs = [Control("K1", "pen test", ftc=("d2",), status="planned")]
    assert uncovered(cs, ["d2"]) == ["d2"]
    cs.append(Control("K2", "scans", ftc=("d2",)))
    assert uncovered(cs, ["d2"]) == []


def test_reuse_counts_frameworks():
    c = Control("K", "x", ftc=("a",), soc2=("CC1.3",))
    assert reuse([c])["K"] == 2


def test_retention_basis_and_window():
    t = date(2028, 3, 13)
    old = Record("documents", "F1", date(2024, 3, 1),
                 date(2027, 4, 15))
    held = Record("documents", "F2", date(2024, 3, 1),
                  date(2028, 4, 15))
    recent = Record("model_cache", "C1", date(2027, 3, 1))
    assert past_due([old, held, recent], t) == [old]


def test_derived_store_without_basis_goes_past_due():
    r = Record("vector_index", "F", date(2027, 3, 1))
    assert past_due([r], date(2029, 3, 2)) == [r]


def _sys():
    return System(stores={"documents", "model_cache"},
                  processes={"gateway"}, agents={"desk"},
                  providers={"model provider"}, offices={"pune"})


def test_drift_finds_agents_and_providers():
    p = Plan("v", date(2025, 6, 1), "QI", {"documents", "fax"},
             set(), {"staff"}, "all staff logins")
    kinds = {d.kind for d in drift(p, _sys(), date(2028, 3, 13))}
    assert {"system not in plan", "plan lists retired system",
            "agent not in plan", "provider not in plan",
            "office not in scope", "MFA scope silent on agents",
            "plan not reviewed"} <= kinds


def test_office_in_inventory_is_not_retired():
    s = _sys()
    p = Plan("v", date(2028, 2, 1), "QI",
             s.stores | s.processes | s.offices, s.providers,
             {"staff", "desk"}, "all individuals; agents equivalent")
    assert drift(p, s, date(2028, 3, 13)) == []


def test_access_review_kinds():
    ppl = [Person("A"), Person("B", date(2027, 4, 20))]
    gs = [Grant("A", "email", "human", mfa=False),
          Grant("B", "sw", "human", mfa=True),
          Grant("B", "email", "human", date(2027, 4, 30), mfa=True),
          Grant("X", "portal", "human", mfa=True),
          Grant("bot.t", "gateway", "agent", owner="B")]
    kinds = sorted(e.kind for e in review(ppl, gs, date(2028, 3, 1)))
    assert kinds == ["agent without approved equivalent",
                     "agent without current owner",
                     "grant for unknown person", "leaver still active",
                     "no MFA", "revoked late"]


def test_agent_with_owner_and_approval_is_clean():
    ppl = [Person("A")]
    g = Grant("bot.t", "gateway", "agent", owner="A",
              qi_approved=True)
    assert review(ppl, [g], date(2028, 3, 1)) == []


def test_report_requires_all_topics():
    r = Report("2027-28", "QI")
    assert r.missing() == TOPICS
    for t in TOPICS:
        r.add(t, "x")
    assert r.missing() == []
    assert "## Results of testing" in r.markdown()
