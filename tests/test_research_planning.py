"""Chapter 29: authority corpus, verifiers, the 2027 scenario engine, pinned experiments."""
import json
from pathlib import Path

import pytest

from levy.core.money import D
from levy.entities.compare import Assumptions as A10, compare as compare10
from levy.entities import qbi
from levy.planning.scenario import Assumptions, run, compare
from levy.research.authorities import load, norm
from levy.research.verify import score_answer, quote_in, check_cites, memo_check, numbers
from levy.rules.pack import get_pack
from chapters.ch29_research_planning import facts as F
from chapters.ch29_research_planning.questions import Q
from chapters.ch29_research_planning.closed_cite_review import REVIEW, counts

HERE = Path(__file__).resolve().parents[1] / "chapters" / "ch29_research_planning"
A = load()


def test_corpus_loads_every_paragraph_from_its_source():
    assert len(A) == 28
    for a in A.values():
        assert len(a.text.split()) >= 10
    assert "15th day of the 3d month" in A["IRC-1362(b)(1)"].text
    assert "3 years and 75 days" in A["RP-2013-30-4.02"].text
    assert "$416,600" in A["RP-2026-35-3.28"].text


def test_every_gold_support_id_exists():
    for _qid, _q, _t, _g, support in Q:
        assert all(s in A for s in support)


@pytest.mark.parametrize("qtype,gold,ans,ok", [
    ("yesno", "no", "No, because ...", True), ("yesno", "no", "yes", False),
    ("date", "2027-03-15", "by 2027-03-15", True), ("year", "2028", "tax year 2028", True),
    ("number", "60", "Generally within 60 days.", True), ("number", "192300", "$192,300", True),
    ("text_any", ["3 years and 75 days"], "within 3 years and 75 days", True),
    ("text_all", ["contribut", "stock"], "contributes assets for stock", True)])
def test_score_answer(qtype, gold, ans, ok):
    assert score_answer(qtype, gold, ans) is ok


def test_quote_check_is_verbatim_and_rejects_ellipsis_and_short_quotes():
    t = A["SSA-2027-BASE"].text
    assert quote_in("For earnings in 2027, this base is $192,300.", [t])
    assert not quote_in("For earnings in 2027 ... $192,300", [t])
    assert not quote_in("this base is", [t])
    c = check_cites(["SSA-2027-BASE", "MADE-UP"], "For earnings in 2027, this base is "
                    "$192,300.", ["SSA-2027-BASE"], ["SSA-2027-BASE"], A)
    assert c["supports"] and c["quote_ok"] and not c["all_known"]


def test_2027_pack_and_parameters():
    p = get_pack("us", 2027)
    assert p.p("std")["mfj"] == 33200
    assert qbi.THRESHOLD[(2027, True)] == 416600
    assert qbi.deduction(D(1030), D(50000), year=2027) == 415


def test_scenario_engine_reproduces_chapter_10_for_2025():
    for profit, sal in ((D(67292), D(48000)), (D(120000), D(55000)),
                        (D(200000), D(65000))):
        a = Assumptions(year=2025, profit=profit, salary=sal, spouse_wages=D(41200),
                        children=1)
        r = compare(a, (0, 12))
        o = compare10(profit, A10(spouse_wages=D(41200), ctc_children=1, salary=sal))
        assert r[0]["total"] == o["sole proprietor"]["total"]
        assert r[12]["total"] == o["S corporation"]["total"]


def test_reyes_2027_scenarios():
    b = dict(year=2027, profit=F.PROFIT_2027, salary=F.SALARY,
             spouse_wages=F.LUCIA_WAGES, children=F.CHILDREN)
    a = run(Assumptions(**b, s_months=0))["total"]
    m = run(Assumptions(**b, s_months=8, s_profit=F.PROFIT_MAY_DEC))["total"]
    y = run(Assumptions(**b, s_months=12))["total"]
    assert (a, m, y) == (30878, 26781, 25949)
    with pytest.raises(ValueError):
        run(Assumptions(**b, s_months=8, s_profit=D(200000)))


def test_balance_sheet_liabilities_below_basis():
    assets, liab = sum(F.ASSETS_BASIS.values()), sum(F.LIABILITIES.values())
    assert (assets, liab) == (92700, 74600) and liab < assets


def test_memo_check_flags_the_basic_failures():
    memo = {"assumptions": ["none"], "facts_to_confirm": [],
            "issues": [{"issue": "x", "confidence": "certain",
                        "analysis": [{"sentence": "Audit risk is low.", "cites": []},
                                     {"sentence": "S", "cites": ["IRC-1362(b)(3)"],
                                      "quote": "treated as made for the next decade of years"}]}]}
    f = memo_check(memo, A, ["1"], {"late": ["IRC-1362(b)(1)"]})
    assert f["M1_uncited"] and f["M2_bad_quote"] and f["M5_audit_lottery"]
    assert f["M7_confidence"] and f["M8_projection"] and f["M9_facts_to_confirm"]
    assert f["M10_issue_missing"] == ["late"]
    assert numbers("$4,097 and 3.5%") == ["4097", "3.5"]


def test_closed_cite_review_covers_every_cached_cite():
    r = json.loads((HERE / "research_results.json").read_text())
    for row in r["rows"]:
        assert [c for c, _, _ in REVIEW[row["id"]]] == row["closed"]["authorities"]
    assert counts() == {"A": 8, "B": 10, "C": 3, "U": 11}


def test_pinned_experiments():
    r = json.loads((HERE / "research_results.json").read_text())
    s = r["summary"]
    assert (s["closed"]["right"], s["retrieved"]["right"], s["oracle"]["right"]) == (10, 13, 13)
    assert (s["retrieved"]["right_and_supported"], s["oracle"]["right_and_supported"]) == (11, 11)
    assert r["retrieval_recall_at_6"] == 13
    wrong = {c: [x["id"] for x in r["rows"] if not x[c]["right"]] for c in
             ("closed", "retrieved", "oracle")}
    assert wrong == {"closed": ["Q01", "Q07", "Q11", "Q12"], "retrieved": ["Q07"],
                     "oracle": ["Q07"]}
    m = json.loads((HERE / "memo_results.json").read_text())
    assert [len(x["text"].split()) for x in m["v1"]] == [1108, 926, 951]
    assert all(x["parsed"] for x in m["v2"])
    p = json.loads((HERE / "plan_results.json").read_text())
    assert [x["saving_B"] for x in p["rows"]] == [4537, 5283, 10423]


@pytest.mark.parametrize("profit,may_dec,salary,saving", [
    (138000, 104000, 58000, 4097), (138000, 104000, 52000, 4831),
    (138000, 104000, 64000, 3363), (138000, 104000, 50000, 5076),
    (138000, 104000, 70000, 2628), (138000, 92000, 58000, 2550),
    (120000, 90000, 58000, 2856), (110000, 83000, 58000, 2184)])
def test_sensitivity_table_in_chapter(profit, may_dec, salary, saving):
    b = dict(year=2027, profit=D(profit), salary=D(salary),
             spouse_wages=F.LUCIA_WAGES, children=F.CHILDREN)
    a = run(Assumptions(**b, s_months=0))["total"]
    m = run(Assumptions(**b, s_months=8, s_profit=D(may_dec)))["total"]
    assert a - m == saving


def test_scenario_components_in_chapter():
    b = dict(year=2027, profit=F.PROFIT_2027, salary=F.SALARY,
             spouse_wages=F.LUCIA_WAGES, children=F.CHILDREN)
    a = run(Assumptions(**b, s_months=0))
    m = run(Assumptions(**b, s_months=8, s_profit=F.PROFIT_MAY_DEC))
    assert a["se_tax"] - m["se_tax"] == 14695
    assert m["income_tax"] - a["income_tax"] == 2002
    assert (m["fica"], m["unemployment"], m["qbi"], m["taxable"]) == (5916, 280, 18259, 120901)


def test_failure_injection_and_the_blind_spot():
    from chapters.ch29_research_planning.inject import run as inject
    got = dict(inject(verbose=False))
    assert got["joined quote"] == ["M2_bad_quote"]
    assert "M5_audit_lottery" in got["audit lottery"]
    assert got["wrong saving"] == ["M4_number"]
    assert "M3_unknown_cite" in got["invented pinpoint"]
    assert got["mid-year cites removed"] == ["M10_issue_missing"]
    assert got["confidence off scale"] == ["M7_confidence"]
    assert got["forecast not an assumption"] == ["M8_projection"]
    assert got["conclusion rewritten to the right answer"] == []
