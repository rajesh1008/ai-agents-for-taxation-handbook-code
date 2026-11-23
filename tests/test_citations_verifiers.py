"""Chapter 36: outline, resolver, entailment parsing, loop, consistency."""
import json
from pathlib import Path

import pytest

from levy.verify import consistency as C
from levy.verify import entail, loop, outline
from levy.verify.resolver import resolve

CH = Path(__file__).resolve().parents[1] / "chapters" / "ch36_citations_verifiers"


def test_outline_ranks_code_and_cfr():
    code = "(b) When\n(1) In general\n(A)\nx\n(i)\ny\n"
    cfr = "( c ) E\n( 1 ) T\n( v ) Deemed\n( A ) Exempt\n"
    assert ("b", "1", "A", "i") in outline.statute(code, outline.CODE)
    assert ("c", "1", "v", "A") in outline.statute(cfr, outline.CFR)


def test_outline_examples_nest_and_duplicates_fail():
    t = "( c ) E\n( 1 ) T\n( vi ) Examples.\nExample 1. a\n(i) x\n(ii) y\n"
    o = outline.statute(t, outline.CFR)
    assert ("c", "1", "vi", "Example 1", "i") in o
    assert ("c", "1", "i") not in o
    with pytest.raises(outline.DuplicatePinpoint):
        outline.statute("(a) x\n(1) y\n(a) z\n(1) w\n", outline.CODE)


@pytest.mark.parametrize("cite,status", [
    ("IRC § 1362(b)(3)", "RESOLVED"),
    ("Treas. Reg. § 301.7701-3(c)(1)(i)", "RESOLVED"),
    ("Circular 230, §10.37(a)(4)", "NO_SUCH_PINPOINT"),
    ("Instructions for Form 2553 (Rev. Dec. 2023), p. 1", "WRONG_EDITION"),
    ("Rev. Proc. 2013-30, 2013-36 I.R.B. 253, § 4.01", "WRONG_REPORTER"),
    ("Rev. Proc. 2013-30, 2013-36 I.R.B. 173, § 4.02", "RESOLVED"),
    ("Rev. Proc. 2026-19, § 3.01", "NOT_HELD"),
    ("Treas. Reg. § 301.7701-3(c)(5)", "NOT_HELD"),
    ("[SSA, Contribution and Benefit Base (2027)]", "RESOLVED"),
    ("IRC § 3121(a)(2)(B); Notice 2008-1", "NOT_HELD"),
    ("the regulations", "UNPARSED"),
])
def test_resolver_statuses(cite, status):
    assert resolve(cite).status == status


def test_resolved_text_is_the_cited_paragraph():
    assert resolve("Treas. Reg. § 301.7701-3(c)(1)(i)").text.startswith(
        "( i ) In general.")
    assert "following taxable year" in resolve("IRC § 1362(b)(3)").text


def test_entail_parsers():
    assert entail.parse_v1("**Yes**\n\nThe source...") == "supported"
    assert entail.parse_v1("No.") == "not_supported"
    src = "the deemed transfer to the corporation is tax-free assuming"
    ok = entail.parse_v2('{"verdict": "supported", "quote": "the deemed '
                         'transfer to the corporation is tax-free"}', src)
    bad = entail.parse_v2('{"verdict": "supported", "quote": "the deemed '
                          'transfer is always taxable to the owner"}', src)
    assert ok["accepted"] and not bad["accepted"]
    assert entail.lexical("x y z", "x y z")["verdict"] == "supported"


def test_loop_revises_then_gates():
    good = {"sentence": "s", "cite": "IRC § 1362(b)(3)",
            "quote": "such election is made after the 15th day of the 3d month"}
    bad = {**good, "cite": "Rev. Rul. 2009-15"}
    texts = iter([json.dumps({"answer": "2028", "claims": [bad]}),
                  json.dumps({"answer": "2028", "claims": [good]})])
    fb = []

    def gen(prev, f):
        fb.append(f)
        return next(texts)

    r = loop.run(gen, lambda c, s: {"verdict": "supported", "accepted": True})
    assert len(r.rounds) == 2 and not r.abstained
    assert "holds no text" in fb[1]
    r2 = loop.run(lambda p, f: json.dumps({"answer": "2028", "claims": [bad]}),
                  lambda c, s: {"verdict": "supported", "accepted": True})
    assert r2.abstained and r2.final["claims"] == [] and len(r2.rounds) == 3


def test_pass_at_and_pass_hat():
    assert C.pass_at(5, 0, 3) == 0 and C.pass_at(5, 5, 1) == 1
    assert C.pass_hat(5, 3, 2) == pytest.approx(0.3)
    assert C.pass_at(5, 3, 2) == pytest.approx(0.9)
    assert C.majority(["a", "b", "a"]) == ("a", pytest.approx(2 / 3))
    assert C.selective([(1.0, True), (0.6, False)], 0.8)["wrong"] == 0


def test_recorded_results():
    r1 = json.loads((CH / "resolve_results.json").read_text())
    assert r1["c_stopped"] == 3 and r1["u_stopped"] == 11
    r2 = json.loads((CH / "entail_results.json").read_text())["summary"]
    assert r2["v2"]["false_accept"] == 0 and r2["lexical"]["false_accept"] == 16
    assert r2["v1"]["false_accept"] == 5
    lab = json.loads((CH / "lab36_results.json").read_text())
    assert all(x["as_expected"] for x in lab["injection"])
    assert lab["stages"]["closed"]["raw_fabricated"] == 11
    assert lab["stages"]["shown"]["out_claims"] == 59
    c4 = json.loads((CH / "consist_results.json").read_text())["summary"]
    assert c4["arith"]["working_shown"]["without"] == [45, 0]
    assert c4["arith"]["pass_hat"]["5"] == pytest.approx(0.167, abs=1e-3)


def test_india_which_act():
    from levy.verify.india import check, governing_act
    assert governing_act(2025) == "1961" and governing_act(2026) == "2025"
    r = check("section 192 of the Income-tax Act, 1961", 2027)
    assert r["status"] == "WRONG_ACT" and r["successor"] == "392"
    assert check("section 44AD of the Income-tax Act, 1961",
                 2026)["status"] == "WRONG_ACT_DISPUTED"
    assert check("section 263 of the Income-tax Act, 2025",
                 2025)["status"] == "WRONG_ACT"
    assert check("section 139(1), Income-tax Act, 1961",
                 2025)["status"] == "RIGHT_ACT"


def test_cases_near_miss_and_elsewhere():
    from levy.verify.cases import lookup, norm_citation
    assert norm_citation("[2023] UKFTT 01007 (TC)") == \
        norm_citation("[2023] UKFTT 1007 (TC)")
    st, k = lookup("David Perrin v HMRC", "", 2019)
    assert st == "NAME_NEAR_MISS" and "lost" in k.outcome
    st, k = lookup("Sudhir Gopi v. Usha Gopi", "(2018) 14 SCC 452", 2018)
    assert st == "CITATION_ELSEWHERE" and "Subba Rao" in k.name
    assert lookup("S. Gurunarayana v. S. Narasimhulu",
                  "(2004) 7 SCC 472", 2004)[0] == "NOT_HELD"
    assert lookup("Christine Perrin v HMRC", "[2018] UKUT 156 (TCC)",
                  2018)[0] == "RESOLVED"


def test_lab36_ablation_each_check_earns_its_place():
    import json
    from pathlib import Path
    d = json.loads((Path(__file__).resolve().parents[1] / "chapters" /
                    "ch36_citations_verifiers" / "lab36_results.json")
                   .read_text())
    assert all(i["as_expected"] for i in d["injection"])
    leaks = {a["fault"].split(":")[0]: a["leaks"] for a in d["ablation"]}
    assert leaks["near miss"] == ["no_judge", "resolver"]
    assert leaks["quote edited by one word"] == ["no_quote", "resolver"]
    assert sum(not a["resolver"] for a in d["ablation"]) == 4
