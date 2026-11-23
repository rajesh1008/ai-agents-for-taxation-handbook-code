"""Tests for levy.prepare (TY2026 engine, pipeline, explain, export, state)."""
from datetime import date
from decimal import Decimal

import pytest

from levy.core.money import D
from levy.core.models import FilingStatus as FS, Dependent
from levy.individual.facts import Household, W2Full, Itemized
from levy.rules.ty2025 import OutOfScope
from levy.prepare.engine2026 import compute, care_rate
from levy.prepare.pipeline import Pipeline, GateFail
from levy.prepare.explain import explain_return, check_explanation
from levy.prepare.export_xml import to_levy_xml
from levy.prepare.state import indiana_it40, RECIPROCAL, COUNTY_RATES
from chapters.ch25_preparer.carters2026 import household as carters


def test_care_rate_floor_joint():
    # Draft Form 2441 (2026) line 8 table: .20 once AGI exceeds 206,000 joint
    assert care_rate(D(15000), True) == D("0.50")
    assert care_rate(D(43000), True) == D("0.36")
    assert care_rate(D(43001), True) == D("0.35")
    assert care_rate(D(150000), True) == D("0.35")
    assert care_rate(D(150001), True) == D("0.34")
    assert care_rate(D(206000), True) == D("0.21")
    assert care_rate(D(206001), True) == D("0.20")


def test_carters_2026_core_lines():
    r = compute(carters())
    assert r.lines["1a wages"] == D(342000)
    assert r.lines["11 AGI"] == D(353183)
    assert r.lines["12 deduction"] == D(40624)          # itemized
    assert r.lines["Sch 3 line 2 dependent care"] == D(600)  # 20% x 3,000
    assert r.lines["19 CTC/ODC"] == D(4900)              # 2x2200 + 500
    assert r.lines["Sch 3 line 5b energy"] == D(0)       # 25C/25D gone
    assert r.trace[0]["deduction"] == "itemized"
    assert r.trace[0]["charity_floor"] == "1766"


def test_heat_pump_out_of_scope():
    h = carters()
    h.heat_pump_cost = D(1000)
    with pytest.raises(OutOfScope, match="25C/25D"):
        compute(h)


def test_wrong_year():
    with pytest.raises(OutOfScope, match="2026"):
        compute(carters(), year=2025)


def test_indiana_hamilton():
    h = carters()
    r = compute(h)
    sw = sum((w.state_withholding for w in h.w2s), D(0))
    lw = sum((w.local_withholding for w in h.w2s), D(0))
    st = indiana_it40(r, h, "Hamilton", sw, lw)
    assert st.form == "IT-40"
    assert COUNTY_RATES["Hamilton"] == D("0.011")
    assert set(RECIPROCAL) == {"KY", "MI", "OH", "PA", "WI"}
    # Schedule 2 homeowner's deduction: lesser of $2,500 or property tax
    assert st.lines["schedule2_homeowner"] == D(2500)
    assert st.lines["indiana_agi"] == D(341183)
    assert st.lines["state_tax"] == D(10065)
    assert st.lines["county_tax"] == D(3753)
    assert st.lines["withholding"] == D(13120)
    assert st.lines["amount_owed"] == D(698)


def test_indiana_unknown_county():
    h = carters()
    r = compute(h)
    with pytest.raises(ValueError, match="not entered"):
        indiana_it40(r, h, "Marion")


def test_pipeline_gate_missing_doc():
    h = carters()
    with pytest.raises(GateFail, match="Brightline"):
        Pipeline(["W-2:Brightline:Emily"], [], state_withholding=D(0),
                 local_withholding=D(0)).run(h)


def test_pipeline_full():
    h = carters()
    docs = ["a", "b"]
    sw = sum((w.state_withholding for w in h.w2s), D(0))
    lw = sum((w.local_withholding for w in h.w2s), D(0))
    res = Pipeline(docs, docs, state_withholding=sw,
                   local_withholding=lw).run(h)
    assert res.ready
    assert res.federal.lines["11 AGI"] == D(353183)
    assert "LevyReturn" in res.xml
    assert "taxYear=\"2026\"" in res.xml
    assert all(not e.issues for e in res.explanations)


def test_explain_templates_clean():
    h = carters()
    r = compute(h)
    for e in explain_return(r, h):
        assert e.issues == [], (e.line, e.issues, e.text)


def test_export_xml_shape():
    h = carters()
    r = compute(h)
    st = indiana_it40(r, h, "Hamilton")
    xml = to_levy_xml(r, h, st)
    assert "schemaNote" in xml
    assert "not an IRS MeF" in xml
    assert "Federal1040" in xml
    assert "StateReturn" in xml
    assert "IN" in xml


def test_noah_odc_ava_leo_ctc():
    h = carters()
    kids = [d for d in h.dependents if d.is_ctc_qualifying_child()]
    others = [d for d in h.dependents if not d.is_ctc_qualifying_child()]
    assert {d.first_name for d in kids} == {"Ava", "Leo"}
    assert {d.first_name for d in others} == {"Noah"}


def test_indiana_form_choice_alex_nguyen():
    from levy.prepare import indiana_form_choice
    assert indiana_form_choice("KY", True, {"wages"})[0] == "IT-40RNR"
    form, note = indiana_form_choice("KY", True, {"wages", "rental"})
    assert form == "IT-40PNR" and "rental" in note
    assert indiana_form_choice("IN", True, {"wages"})[0] == "IT-40"
    assert indiana_form_choice("IL", True, {"wages"})[0] == "IT-40PNR"
    assert indiana_form_choice("OH", False, {"wages"})[0] == "IT-40PNR"


def test_noisy_extract_validator_offline():
    from chapters.ch25_preparer.noisy_extract_exp import (validate,
                                                          normalise, render)
    doc = ("Form W-2 (2025), employer X: box 1 wages, tips, other "
           "compensation B4 875.99; box 2 federal income tax withheld "
           "5,941.25.")
    assert "84875.99" in normalise(doc)
    ok = {"w2s": [{"wages": "84875.99", "federal_withholding": "5941.25"}]}
    assert validate(ok, doc) == []
    dropped = {"w2s": [{"wages": "4875.99",
                        "federal_withholding": "5941.25"}]}
    assert any("not found" in w for w in validate(dropped, doc))
    swapped = {"w2s": [{"wages": "5941.25",
                        "federal_withholding": "84875.99"}]}
    assert "withholding exceeds wages" in validate(swapped, doc)


def test_noisy_render_is_reproducible():
    import json
    from chapters.ch25_preparer.noisy_extract_exp import render, DATA
    c = json.loads(sorted(DATA.glob("AG-*.json"))[0].read_text())["input"]
    assert render(c, "scan", 0) == render(c, "scan", 0)
    assert render(c, "clean", 0) != render(c, "hard", 0)


def test_noisy_results_recorded():
    import json
    from chapters.ch25_preparer.noisy_extract_exp import OUT
    s = json.loads(OUT.read_text())["summary"]
    assert s["clean"]["facts_exact"] == 51
    for lv in ("scan", "hard"):
        assert s[lv]["wrong_missed"] == 0
