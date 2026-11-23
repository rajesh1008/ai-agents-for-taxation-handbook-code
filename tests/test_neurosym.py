from decimal import Decimal as D

from levy.neurosym.cases import make_cases, solve
from levy.neurosym.cost import case_cost, tally
from levy.neurosym.direct import read_answer
from levy.neurosym.parse import extract_json, validate
from levy.neurosym.policy import agree


def test_cost_matches_jurayj_formula():
    assert case_cost(D(10000), None) == D(270)               # abstain
    assert case_cost(D(10000), D(10500)) == D(500)           # overstatement
    assert case_cost(D(10000), D(9000)) == D(0)              # small understatement
    assert case_cost(D(20000), D(14000)) == D(1200)          # 6,000 > 5,000
    assert case_cost(D(100000), D(90000)) == D(0)            # 10,000 not > 10,000
    assert case_cost(D(100000), D(89000)) == D(2200)         # 11,000 > 10,000


def test_tally_break_even():
    t = tally([(D(100), D(100)), (D(100), None), (D(100), D(150))])
    assert (t.correct, t.incorrect, t.abstained) == (1, 1, 1)
    assert t.break_even == D("106.67")


def test_cases_are_deterministic_and_solved_by_the_pack():
    a, b = make_cases(8), make_cases(8)
    assert [c.text for c in a] == [c.text for c in b]
    assert all(solve(c.facts) == c.answer for c in a)


def test_hand_checked_case():
    f = dict(filing_status="single", wages=40050, taxable_interest=0,
             ordinary_dividends=0, qualified_dividends=0,
             age65_or_blind_boxes=1, can_be_claimed_as_dependent=False)
    assert solve(f) == 2441     # 40,050 - 17,750 = 22,300; Tax Table row midpoint


def test_validator_refuses_bad_parses():
    good = dict(filing_status="mfj", wages="85,000", taxable_interest=0,
                ordinary_dividends=0, qualified_dividends=0,
                age65_or_blind_boxes=0, can_be_claimed_as_dependent=False)
    out, why = validate(good)
    assert why == "ok" and out["wages"] == 85000
    assert validate(None)[0] is None
    assert "keys wrong" in validate({**good, "tax": 1})[1]
    assert "filing status" in validate({**good, "filing_status": "married"})[1]
    assert "exceed" in validate({**good, "ordinary_dividends": 10, "qualified_dividends": 20})[1]
    assert "true/false" in validate({**good, "can_be_claimed_as_dependent": "no"})[1]


def test_extract_json_and_answer_reader():
    assert extract_json('<think>x</think>```json\n{"a": 1}\n```') == {"a": 1}
    assert read_answer("work...\nANSWER: $12,345") == D(12345)
    assert read_answer("no answer here") is None


def test_agree_policy():
    assert agree(D(5), D(5)) == D(5)
    assert agree(D(5), D(6)) is None
    assert agree(None, D(6)) is None


def test_explain_check_flags_invented_numbers():
    from levy.neurosym.explain_check import invented
    allowed = [40050, 17750, 22300, 2441, "0.10", "0.12"]
    good = ("Your wages of $40,050 less the $17,750 standard deduction leave "
            "$22,300 of taxable income; the Tax Table gives $2,441, at 10% and 12%.")
    assert invented(good, allowed) == []
    bad = "Your refund will be about $310, and your rate is 15%."
    assert invented(bad, allowed) == [D(310), D("0.15")]


def test_regex_reader_matches_template_cases_and_abstains_otherwise():
    from levy.neurosym.regex_path import read
    cases = make_cases(24)
    assert all(read(c.text) == c.facts for c in cases)
    assert read("My mum is a widow and worked at the library.") is None
