from decimal import Decimal

import pytest

from levy.core.money import D, ZERO
from levy.rules.factgraph import (Add, All, ConflictError, Const, CycleError,
                                  Default, Dep, Exc, FactDictionary, Graph, If,
                                  Mul, Result, RuleError)
from levy.rules.pack import Param, RulePack, register
from levy.rules.packs import get_pack
from levy.rules.testing import forall, household, value

US25 = get_pack("us", 2025).build()
US26 = get_pack("us", 2026).build()
CARTERS = {"/filingStatus": "mfj", "/w2Box1Total": D("301510"), "/otherWages": 0,
           "/taxableInterest": D("1240"), "/qualifiedDividends": D("2410"),
           "/ordinaryDividends": D("2860"), "/retirementIncome": 0,
           "/capitalGain": D("7109"), "/qdcgNetGain": D("4890"),
           "/schedule1Income": 0, "/adjustments": 0,
           "/canBeClaimedAsDependent": False, "/dualStatusAlien": False,
           "/agedBlindBoxes": 0, "/electsToItemize": False, "/qbiDeduction": 0,
           "/schedule1A": 0}


# --- the engine -------------------------------------------------------------
def tiny():
    d = FactDictionary("t")
    d.writable("/a", "dollar")
    d.writable("/b", "dollar")
    d.derived("/c", "dollar", Add([Dep("/a"), Dep("/b")]), "line c")
    return d


def test_writable_derived_and_completeness():
    g = Graph(tiny(), {"/a": "12550.00"})
    assert g.get("/c") == Result(None, False)
    assert g.missing("/c") == ["/b"]
    g.set("/b", "300")
    assert g.get("/c") == Result(D("12850.00"), True)


def test_derived_fact_cannot_be_set_and_float_refused():
    g = Graph(tiny())
    with pytest.raises(RuleError):
        g.set("/c", 1)
    with pytest.raises(TypeError):
        g.set("/a", 1.5)


def test_all_short_circuits_to_complete_false():
    d = FactDictionary("t")
    for x in "abc":
        d.writable(f"/{x}", "bool")
    d.derived("/ok", "bool", All([Dep("/a"), Dep("/b"), Dep("/c")]), "test")
    g = Graph(d, {"/a": True})
    assert g.get("/ok") == Result(None, False)
    g.set("/b", False)
    assert g.get("/ok") == Result(False, True)
    assert g.missing("/ok") == []          # C no longer matters


def test_cycle_and_unknown_dependency_refused():
    d = FactDictionary("t")
    d.derived("/x", "dollar", Dep("/y"), "x")
    d.derived("/y", "dollar", Dep("/x"), "y")
    with pytest.raises(CycleError):
        d.validate()
    d2 = FactDictionary("t")
    d2.derived("/x", "dollar", Dep("/nope"), "x")
    with pytest.raises(RuleError):
        d2.validate()


def test_derived_fact_needs_a_source():
    d = FactDictionary("t")
    with pytest.raises(RuleError):
        d.derived("/x", "dollar", Const(1), "")


def test_default_logic_conflict_is_reported():
    d = FactDictionary("t")
    d.writable("/dep", "bool")
    d.writable("/mfsSpouseItemizes", "bool")
    flat = Default(Const(D(15750)), [
        Exc(Dep("/dep"), Const(D(1350)), "63(c)(5)"),
        Exc(Dep("/mfsSpouseItemizes"), Const(D(0)), "63(c)(6)")])
    d.derived("/std", "dollar", flat, "IRC 63(c)")
    g = Graph(d, {"/dep": True, "/mfsSpouseItemizes": True})
    with pytest.raises(ConflictError) as e:
        g.get("/std")
    assert "63(c)(5)" in str(e.value) and "63(c)(6)" in str(e.value)


def test_nested_default_gives_63c6_priority():
    g = Graph(US25, dict(CARTERS, **{"/filingStatus": "mfs",
                                     "/spouseItemizesSeparately": True,
                                     "/canBeClaimedAsDependent": True,
                                     "/earnedIncome": D(5000)}))
    assert g.get("/standardDeduction").value == 0


def test_dependent_standard_deduction():
    g = Graph(US25, dict(CARTERS, **{"/filingStatus": "single",
                                     "/canBeClaimedAsDependent": True,
                                     "/earnedIncome": D(4000)}))
    assert g.get("/standardDeduction").value == D(4450)
    g.set("/earnedIncome", D(500))
    assert g.get("/standardDeduction").value == D(1350)


def test_relevance_mfs_only_question():
    mfj = set(Graph(US25, {"/filingStatus": "mfj"}).missing("/line16"))
    mfs = set(Graph(US25, {"/filingStatus": "mfs"}).missing("/line16"))
    assert "/spouseItemizesSeparately" not in mfj
    assert "/spouseItemizesSeparately" in mfs


def test_relevance_drops_earned_income_when_not_a_dependent():
    g = Graph(US25, {"/filingStatus": "mfj", "/canBeClaimedAsDependent": False,
                     "/electsToItemize": False})
    m = g.missing("/line16")
    assert "/earnedIncome" not in m and "/itemizedDeductions" not in m


# --- the packs --------------------------------------------------------------
def test_carters_2025_matches_signed_return():
    g = Graph(US25, CARTERS)
    assert g.get("/line11a").value == 312719
    assert g.get("/line15").value == 281219
    assert g.get("/line16").value == 52530


def test_2026_pack_uses_2026_parameters():
    g = Graph(US26, CARTERS)
    assert g.get("/line12e").value == 32200
    assert g.get("/line15").value == 312719 - 32200


def test_no_pack_for_unbuilt_year():
    with pytest.raises(KeyError):
        get_pack("us", 2028)


def test_register_refuses_unsourced_parameter():
    with pytest.raises(ValueError):
        register(RulePack("xx", 2026, "t", None, None,
                          {"rate": Param(D("0.1"), "")}, lambda p, d: None))


def test_explain_carries_sources():
    lines = Graph(US25, CARTERS).explain("/line15", max_depth=1)
    assert "Form 1040 (2025) line 15" in lines[0]
    assert any("line 14" in x for x in lines)


def test_indiana_exemptions_and_tax():
    d = get_pack("us", 2025).build()
    get_pack("us-in", 2025).build(d)
    g = Graph(d, dict(CARTERS, **{"/in/addBacks": 0, "/in/deductions": 0,
                                  "/in/spouse": True, "/in/dependents": 3,
                                  "/in/county": "Hamilton",
                                  "/in/dependent1/additional": True,
                                  "/in/dependent2/additional": True}))
    assert g.missing("/in/stateTax") == ["/in/dependent3/additional"]
    g.set("/in/dependent3/additional", True)
    assert g.get("/in/exemptions").value == 2000 + 3000 + 4500
    line7 = 312719 - 9500
    assert g.get("/in/line7").value == line7
    assert g.get("/in/stateTax").value == round(line7 * Decimal("0.03"))
    assert g.get("/in/countyTax").value == D(line7 * Decimal("0.011")).quantize(D(1))


def test_indiana_2026_refuses_unentered_county():
    # Hamilton is entered for 2026 (DN #1); Marion is absent from COUNTY_RATES
    # so the enum choices reject it at write time.
    d = get_pack("us", 2026).build()
    get_pack("us-in", 2026).build(d)
    with pytest.raises(RuleError, match="Marion"):
        Graph(d, dict(CARTERS, **{"/in/addBacks": 0, "/in/deductions": 0,
                                  "/in/spouse": True, "/in/dependents": 0,
                                  "/in/county": "Marion"}))
    g = Graph(d, dict(CARTERS, **{"/in/addBacks": 0, "/in/deductions": 0,
                                  "/in/spouse": True, "/in/dependents": 0,
                                  "/in/county": "Hamilton"}))
    assert g.get("/in/countyTax").complete
    assert g.get("/in/stateTax").complete


def test_gst_intra_and_inter_state():
    d = get_pack("in-gst", 2026).build()
    g = Graph(d, {"/gst/supplierState": "27", "/gst/placeOfSupply": "27",
                  "/gst/taxableValue": "400000", "/gst/rate": "0.18"})
    assert (g.get("/gst/cgst").value, g.get("/gst/sgst").value,
            g.get("/gst/igst").value) == (D("36000.00"), D("36000.00"), 0)
    g.set("/gst/placeOfSupply", "29")
    assert g.get("/gst/igst").value == D("72000.00")
    assert g.get("/gst/cgst").value == 0


def test_gst_matches_ch11_split():
    from levy.indirect.gst import split
    d = get_pack("in-gst", 2026).build()
    g = Graph(d, {"/gst/supplierState": "27", "/gst/placeOfSupply": "27",
                  "/gst/taxableValue": "472000.55", "/gst/rate": "0.18"})
    s = split("27AABCN1234F1Z5", "27", D("472000.55"), D("0.18"))
    assert g.get("/gst/cgst").value == s["CGST"]


def test_uk_vat():
    d = get_pack("gb-vat", 2026).build()
    g = Graph(d, {"/vat/category": "standard", "/vat/net": "1000",
                  "/vat/turnover12m": "85000", "/vat/expectedNext30": "0"})
    assert g.get("/vat/vat").value == D("200.00")
    assert g.get("/vat/mustRegister").value is False
    g.set("/vat/expectedNext30", "95000")
    assert g.get("/vat/mustRegister").value is True
    g.set("/vat/category", "exempt")
    assert g.get("/vat/inputTaxRecoverable").value is False


# --- properties -------------------------------------------------------------
def test_property_tax_never_decreases_with_wages():
    def prop(c):
        lo = value(US25, c, "/line16")
        hi = value(US25, dict(c, **{"/w2Box1Total": c["/w2Box1Total"] + 100}),
                   "/line16")
        return None if hi >= lo else f"tax fell from {lo} to {hi}"
    assert forall(household, prop, n=200) is None


def test_property_tax_bounded_by_top_rate():
    def prop(c):
        ti, tax = value(US25, c, "/line15"), value(US25, c, "/line16")
        return None if 0 <= tax <= ti * D("0.37") + 1 else f"tax {tax} on {ti}"
    assert forall(household, prop, n=200) is None


def test_property_qss_equals_mfj():
    def prop(c):
        a = value(US25, dict(c, **{"/filingStatus": "qss"}), "/line16")
        b = value(US25, dict(c, **{"/filingStatus": "mfj"}), "/line16")
        return None if a == b else f"{a} != {b}"
    assert forall(household, prop, n=100) is None


def test_property_every_line_complete_when_inputs_are():
    def prop(c):
        g = Graph(US25, c)
        bad = [p for p, f in US25.facts.items()
               if not f.writable and not g.get(p).complete]
        return None if not bad else f"incomplete: {bad}"
    assert forall(household, prop, n=50) is None


def test_property_irrelevant_fact_never_changes_result():
    def prop(c):
        a = value(US25, dict(c, **{"/filingStatus": "mfj"}), "/line16")
        b = Graph(US25, dict(c, **{"/filingStatus": "mfj",
                                   "/spouseItemizesSeparately": True})).get("/line16")
        return None if b.value == a else f"{a} -> {b.value}"
    assert forall(household, prop, n=100) is None


# --- review diff and interview ------------------------------------------------
def test_pack_diff_2025_to_2026():
    from levy.rules.diff import diff
    d = diff(get_pack("us", 2025), get_pack("us", 2026))
    changed = {k: (a, b) for k, a, b in d["changed"]}
    assert changed["std.mfj"] == (D(31500), D(32200))
    assert changed["aged_blind"] == (D(1600), D(1650))
    assert len(d["changed"]) == 36
    assert d["facts_added"] == d["facts_removed"] == d["facts_reshaped"] == []


def test_interview_never_asks_irrelevant_questions():
    from chapters.ch18_rules_as_code.interview_demo import HOUSEHOLDS, interview
    asked, r, n = interview(2026, HOUSEHOLDS["Carters (2026, 2025 facts)"])
    assert r.complete and r.value == 51864
    assert "/spouseItemizesSeparately" not in asked
    assert "/earnedIncome" not in asked and "/itemizedDeductions" not in asked
    assert len(asked) == 17 and n == 20


def test_gap_households_2025():
    base = {"/otherWages": 0, "/taxableInterest": 0, "/ordinaryDividends": 0,
            "/qualifiedDividends": 0, "/retirementIncome": 0, "/capitalGain": 0,
            "/qdcgNetGain": 0, "/schedule1Income": 0, "/adjustments": 0,
            "/dualStatusAlien": False, "/electsToItemize": False,
            "/qbiDeduction": 0, "/schedule1A": 0, "/spouseItemizesSeparately": False}
    widow = dict(base, **{"/filingStatus": "single", "/w2Box1Total": D(40000),
                          "/canBeClaimedAsDependent": False, "/agedBlindBoxes": 1})
    g = Graph(US25, widow)
    assert g.get("/line12e").value == 15750 + 2000
    assert g.get("/line15").value == 40000 - 17750
    student = dict(base, **{"/filingStatus": "single", "/w2Box1Total": D(6200),
                            "/canBeClaimedAsDependent": True,
                            "/earnedIncome": D(6200), "/agedBlindBoxes": 0})
    assert Graph(US25, student).get("/line12e").value == 6650
    separate = dict(base, **{"/filingStatus": "mfs", "/w2Box1Total": D(52000),
                             "/canBeClaimedAsDependent": False,
                             "/agedBlindBoxes": 0,
                             "/spouseItemizesSeparately": True})
    g = Graph(US25, separate)
    assert g.get("/line12e").value == 0 and g.get("/line15").value == 52000


def test_gap_households_round_two_match_hand_computation():
    from chapters.ch18_rules_as_code.mutants import GAPS
    for facts, line, want in GAPS:
        assert Graph(US25, facts).get(line).value == want


def test_every_mutant_killed_by_some_test():
    from chapters.ch18_rules_as_code.mutants import run
    out = run(verbose=False)
    assert out["killed_by_any_test"] == out["mutants"] == 10


def test_scope_accepts_carters_documents():
    from levy.rules.scope import check, US_FEDERAL_1040_TO_16 as S
    r = check(S, ["W-2", "1099-INT", "1099-DIV"], ["/line15", "/line16"])
    assert r.in_scope and r.reasons == []


def test_scope_refuses_known_gaps_and_unknown_documents_and_lines():
    from levy.rules.scope import check, US_FEDERAL_1040_TO_16 as S
    r = check(S, ["W-2", "Form 6251", "Form 1098-T"], ["/line16", "/line19"])
    assert not r.in_scope
    text = " ".join(r.reasons)
    assert "Form 6251: known gap" in text
    assert "Form 1098-T: not a document" in text
    assert "/line19: outside" in text
