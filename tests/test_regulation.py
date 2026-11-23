from datetime import date

import numpy as np

from levy.regulation.aiact import System, classify, high_risk
from levy.regulation.fairness import (counterfactual, rate_ratio,
                                      reasons, select)
from levy.regulation.statelaw import Use, colorado, duties, utah

D = date(2028, 4, 24)


def test_out_of_scope_without_eu_output():
    s = System("x", "x", "hiring", annex_iii="4(a)", profiling=True)
    r = classify(s)
    assert r.tier == "out" and not r.in_scope and r.obligations == []


def test_profiling_defeats_derogation():
    s = System("x", "x", "staff", output_in_eu=True, annex_iii="4(b)",
               derogation="a", profiling=True, at_workplace=True)
    assert high_risk(s)[0]
    r = classify(s)
    assert r.tier == "high"
    assert "Art 26(7)" in [o.provision for o in r.obligations]
    assert all(o.applies_from == date(2027, 12, 2)
               for o in r.obligations if o.provision.startswith("Art 26"))


def test_derogation_without_profiling_is_noted():
    s = System("x", "x", "slots", output_in_eu=True, annex_iii="4(a)",
               derogation="a")
    r = classify(s)
    assert r.tier == "minimal" and "Art 6(4)" in r.note


def test_art50_roles_and_exceptions():
    chat = System("c", "c", "chat", role="both", output_in_eu=True,
                  interacts=True, generates=True)
    vendor = System("v", "v", "chat", role="deployer",
                    output_in_eu=True, interacts=True, generates=True)
    news = System("n", "n", "news", role="deployer", output_in_eu=True,
                  publishes_public_interest=True, editorial_review=True)
    p = [o.provision for o in classify(chat).obligations]
    assert "Art 50(1)" in p and "Art 50(2)" in p
    assert classify(vendor).tier == "minimal"
    assert classify(news).tier == "minimal"


def test_art50_2_grace_for_existing_systems():
    s = System("g", "g", "gen", role="provider", output_in_eu=True,
               generates=True, on_market_before=date(2026, 3, 1))
    o = [o for o in classify(s).obligations
         if o.provision == "Art 50(2)"][0]
    assert o.applies_from == date(2026, 12, 2)


def test_colorado_tax_reading_and_dates():
    u = Use("f", True, "tax", True, co_people=10)
    assert colorado(u, D) == []
    assert len(colorado(u, D, tax_is_financial=True)) == 4
    assert colorado(u, date(2026, 12, 31), True) == []
    chat = Use("c", True, "tax", True, co_people=10, nl_only_aup=True)
    assert colorado(chat, D, True) == []


def test_utah_sunset():
    u = Use("c", True, "tax", False, ut_people=2,
            generative_high_risk=True)
    assert utah(u, date(2027, 6, 30))
    assert utah(u, date(2027, 7, 1)) == []
    assert duties(u, D) == []


def test_selection_and_ratio():
    s = np.array([5., 4, 3, 2, 1, 0, 0, 0, 0, 0])
    g = np.array([1, 1, 0, 0, 0, 0, 0, 0, 1, 1])
    sel, cut = select(s, 0.2)
    assert sel.sum() == 2 and cut == 4.0
    ratio, r1, r0 = rate_ratio(sel, g)
    assert r1 == 0.5 and r0 == 0.0 and ratio == float("inf")


def test_reasons_and_counterfactual():
    coef = np.array([2.0, 1.0])
    x = np.array([1.0, 3.0])
    rs = reasons(coef, x, ["a", "b"], np.array([0.0, 0.0]))
    assert [r[0] for r in rs] == ["b", "a"]
    cf = counterfactual(coef, 0.0, x, 4.0, ["a", "b"],
                        {"a": (0, 1), "b": (0, 10)})
    assert cf[0] == "b" and 2 * 1.0 + cf[1] < 4.0
