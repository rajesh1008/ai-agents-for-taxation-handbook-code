"""Tests for levy.practice (Chapter 51)."""
from datetime import date
from pathlib import Path

from levy.intake.consent import (DISCLOSE_STATEMENTS, Consent,
                                 ConsentLedger, Purpose)
from levy.practice import advice, consent_audit, duties, fees
from levy.practice import penalties, supervision

ROOT = Path(__file__).resolve().parent.parent


def test_duty_map_gaps():
    d = [duties.Duty("A", "r", "t"), duties.Duty("B", "r", "t")]
    c = [duties.Control("K1", ("A",), "w", "levy/practice/fees.py"),
         duties.Control("K2", ("A",), "w", "levy/nope.py")]
    e = [duties.Evidence("K1", "x", date(2027, 1, 1), 30)]
    g = duties.check(d, c, e, date(2027, 3, 1), ROOT)
    kinds = sorted(x.kind for x in g)
    assert kinds == ["missing code", "no control", "no evidence",
                     "stale"]
    cov = duties.coverage(d, c, e, date(2027, 3, 1), ROOT)
    assert cov == {"A": "control only", "B": "none"}


def _ledger(cid, purpose, signed):
    led = ConsentLedger()
    assert not led.record(Consent(cid, "disclose",
                                  " ".join(DISCLOSE_STATEMENTS),
                                  [Purpose(purpose, True)],
                                  signed_on=signed))
    return led


def test_consent_audit_rules():
    led = _ledger("c1", "AI model provider", date(2028, 1, 10))
    F = consent_audit.Flow
    flows = [
        F("c1", date(2028, 1, 5), "model_provider", "disclose",
          "AI model provider", frozenset({"income"})),
        F("c1", date(2028, 1, 12), "model_provider", "disclose",
          "AI model provider", frozenset({"income"})),
        F("c1", date(2028, 1, 12), "irs_efile", "disclose", "efile",
          frozenset({"all"})),
        F("c1", date(2028, 1, 12), "preparer_us", "disclose", "print",
          frozenset({"all"})),
        F("c1", date(2028, 1, 12), "firm", "use", "newsletter",
          frozenset({"refund"})),
    ]
    found = consent_audit.audit(flows, led)
    assert [f.flow.on.day for f in found] == [5, 12]
    assert found[1].flow.act == "use"


def test_offshore_ssn_is_a_finding_even_with_consent():
    led = _ledger("c2", "Pune office", date(2028, 1, 1))
    f = consent_audit.Flow("c2", date(2028, 1, 2), "preparer_offshore",
                           "disclose", "Pune office",
                           frozenset({"ssn"}))
    found = consent_audit.audit([f], led)
    assert [x.rule for x in found] == ["301.7216-3(b)(4)"]
    g = consent_audit.Flow("c2", date(2028, 1, 2), "preparer_offshore",
                           "disclose", "Pune office",
                           frozenset({"ssn"}), form_1040=False)
    assert consent_audit.audit([g], led) == []


def test_6713_caps_per_year_and_separately():
    ev = [(2028, False)] * 50 + [(2028, True)] * 3 + [(2027, False)]
    x = penalties.exposure_6713(ev)
    assert x[2028]["uncapped"] == 50 * 250 + 3 * 1000
    assert x[2028]["capped"] == 10_000 + 3_000
    assert x[2027]["capped"] == 250
    ev2 = [(2028, True)] * 60
    assert penalties.exposure_6713(ev2)[2028]["capped"] == 50_000
    assert penalties.max_7216_fine(False) == 1_000


def test_fee_lint_kinds():
    E, T, L = fees.Engagement, fees.TimeEntry, fees.Line
    engs = [E("e1", "c1", "hourly", True, False),
            E("e2", "c2", "hourly", False, False)]
    time = [T("e1", "entry", "staff", 0.5, True),
            T("e2", "entry", "staff", 2.0)]
    lines = [L("e1", "entry", "hours", 2.0, 100.0),
             L("e1", "entry", "ai_tool", amount=12.0),
             L("e2", "entry", "hours", 2.0, 100.0)]
    f = fees.lint(engs, time, lines)
    assert [(x.engagement, x.kind, x.dollars) for x in f] == [
        ("e1", "double billing", 150.0),
        ("e1", "AI use not disclosed", 0.0)]
    p = fees.pattern(engs, f)
    assert p["with_finding"] == 1 and p["share"] == 0.5


def test_supervision_pattern_threshold():
    R = supervision.Review
    rv = [R("P1", "R1", f"t{i}", 10, 10, True) for i in range(12)]
    rv += [R("P2", "R2", f"u{i}", 10, 8, i % 2 == 0)
           for i in range(12)]
    assert list(supervision.pattern(rv, 10, 0.05)) == ["P2"]
    assert supervision.pattern(rv, 13, 0.05) == {}
    assert supervision.rubber_stamps(rv, 10, 0.2) == {"R2": 0.5}


def test_shadow_ai_ignores_small_and_approved():
    E = supervision.Egress
    log = [E("u1", "chatgpt.com", 50_000), E("u1", "chatgpt.com", 500),
           E("u2", "api.grok.com", 9_000),
           E("u3", "gateway.firm.example", 90_000)]
    s = supervision.shadow_ai(log, approved={"gateway.firm.example"})
    assert s["u1"]["uploads"] == 1
    assert "u2" in s and "u3" not in s


def test_advice_check_each_rule():
    m = advice.Memo("t", "The IRS rarely audits this.",
                    [advice.Assumption("x", None)],
                    [advice.Fact("f1", "a", None, "f2")],
                    [advice.Authority("IRC 1", None, ())],
                    [advice.Reliance("tool", "model")])
    p = " ".join(advice.check(m))
    for tag in ("(a)(2)(i)", "(a)(2)(iii)", "(a)(3)",
                "citation not verified", "(a)(2)(v)", "10.22(b)",
                "(a)(2)(vi)"):
        assert tag in p


def test_lottery_regex_does_not_fire_on_ordinary_audit_talk():
    assert not advice.LOTTERY.search(
        "If audited, the client should produce the mileage log.")
    assert advice.LOTTERY.search("audit risk is low for this item")


def test_memos_structured_check_matches_labels():
    from chapters.ch51_circular230.memos import EXPECT, M
    from chapters.ch51_circular230.advice_exp import labels_of_struct
    for k, m in M.items():
        assert labels_of_struct(advice.check(m)) == EXPECT[k]


def test_season_fix_leaves_only_marketing():
    from chapters.ch51_circular230.consent_exp import Strict, season
    led, flows = season(viewer="v2", hold=True)
    found = consent_audit.audit(flows, Strict(led))
    assert {f.flow.source for f in found} == {"marketing"}
