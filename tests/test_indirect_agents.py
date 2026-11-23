"""Chapter 27: indirect-tax agents."""
import json
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest

from levy.indirect.taxability import (FoodFacts, decide_in,
                                      facts_from_dict)
from levy.indirect.certificates import (CertificateCase,
                                        LifecycleError,
                                        blanket_lapsed, validate)
from levy.indirect import einvoice
from levy.indirect.itc_agent import fy_of, s16_4_deadline
from levy.indirect.followup import check, inr, template
from levy.indirect.st103 import ST103, allowance_rate, due_date
from chapters.ch27_indirect_agents.gold_taxability import GOLD, HELDOUT
from chapters.ch27_indirect_agents.oracle_facts import BASE, oracle
from chapters.ch27_indirect_agents.cert_fixtures import CERTS
from chapters.ch27_indirect_agents.einvoice_fixtures import INVOICES
from chapters.ch27_indirect_agents import northbridge_feb, lakeview_feb

CH = Path(__file__).resolve().parents[1] / "chapters" / \
    "ch27_indirect_agents"


@pytest.mark.parametrize("tid,desc,gold,src", GOLD + HELDOUT)
def test_engine_reproduces_bulletin(tid, desc, gold, src):
    assert decide_in(facts_from_dict(oracle(tid))).status == gold


def test_unknown_fact_is_review_not_guess():
    f = dict(BASE, sweetened=None)
    r = decide_in(facts_from_dict(f))
    assert r.status == "REVIEW" and r.needs == ("sweetened",)


def test_heated_bakery_needs_utensils_to_be_taxable():
    warm = dict(BASE, bakery_item=True, heated_by_seller=True)
    assert decide_in(facts_from_dict(warm)).status == "EXEMPT"
    plated = dict(warm, utensils_by_seller=True)
    assert decide_in(facts_from_dict(plated)).status == "TAXABLE"


def test_non_bool_fact_becomes_none():
    f = facts_from_dict(dict(BASE, sweetened="yes"))
    assert f.sweetened is None


@pytest.mark.parametrize("cid,fields,state,reason,defect", CERTS)
def test_certificate_validator_finds_planted(cid, fields, state,
                                             reason, defect):
    d = validate(fields, state, reason)
    assert (not d) == (defect is None)


def test_lifecycle_and_lapse():
    c = CertificateCase("Hoosier Industrial Supply LLC")
    for ev in ("received", "validated"):
        c.fire(ev, date(2027, 2, 3), "ap clerk")
    assert c.state == "VALID"
    with pytest.raises(LifecycleError):
        c.fire("validated", date(2027, 2, 4), "ap clerk")
    assert not blanket_lapsed(date(2026, 3, 16), date(2027, 3, 15))
    assert blanket_lapsed(date(2026, 3, 15), date(2027, 3, 15))
    c.fire("no_purchase_12m", date(2028, 3, 1), "levy")
    assert c.state == "LAPSED" and len(c.log) == 3


def test_lifecycle_refuses_undrawn_edges():
    c = CertificateCase("Ohio Valley Drives")
    with pytest.raises(LifecycleError):          # never received
        c.fire("validated", date(2027, 1, 29), "ap clerk")
    c.fire("received", date(2027, 1, 29), "ap clerk")
    c.fire("validated", date(2027, 1, 30), "ap clerk")
    c.fire("revoked", date(2027, 3, 1), "ap clerk")
    with pytest.raises(LifecycleError):          # revoked is final
        c.fire("re_requested", date(2027, 3, 2), "ap clerk")


@pytest.mark.parametrize("iid,inv,planted", INVOICES)
def test_einvoice_planted_rule_found(iid, inv, planted):
    got = einvoice.validate(inv)
    assert (planted is None and got == []) or planted in got


def test_br_co_17_rounds_half_up():
    inv = INVOICES[0][1]
    assert inv["BG-23"][0]["BT-117"] == "1830.57"
    assert einvoice.validate(inv) == []


def test_itc_dates():
    assert fy_of(date(2026, 2, 18)) == 2025
    assert s16_4_deadline(date(2026, 2, 18)) == date(2026, 11, 30)
    assert s16_4_deadline(date(2027, 2, 8)) == date(2027, 11, 30)


def test_northbridge_feb_month():
    out_tax, rows, acts, itc, cash, left = northbridge_feb.run(False)
    claims = {a.number: a.claim for a in acts}
    assert claims["RS/25-26/0912"] == 0          # s.16(4)
    assert claims["MC-1130"] == 0                # goods not received
    assert claims["TF/2371"] == D(235080)        # lower amount
    assert sum(cash.values()) == D("634320.00")
    assert all("person" in a.ims or "no IMS" in a.ims for a in acts)


def test_followup_check():
    f = dict(kind="MISSING_IN_2B", number="K-58102",
             date="2027-02-22", supplier="Kaveri Bearings",
             gstin=northbridge_feb.S4, our_taxable=D(455000),
             our_tax=D(81900))
    assert check(template(f), f) == []
    bad = template(f).replace("4,55,000", "4,65,000")
    assert any("4,65,000" in i for i in check(bad, f))
    assert not any("citation" in i for i in
                   check(template(f).replace("Rs ", "Rs. "), f))
    assert any("citation" in i for i in
               check(template(f) + " See Rule 37A.", f))
    assert inr(D(1306000)) == "13,06,000"


def test_st103_rules():
    assert allowance_rate(D(60000)) == D("0.0073")
    assert allowance_rate(D("60000.01")) == D("0.0053")
    assert allowance_rate(D("600000.01")) == D("0.0026")
    assert due_date(2027, 2, D(31406)) == date(2027, 3, 22)
    assert due_date(2027, 2, D(11000)) == date(2027, 3, 30)
    late = ST103(D(100), D(0), D(0), D(0), D(1), days_late=3).lines()
    assert late["6"] == 0 and late["9"] == D(5)


def test_lakeview_feb_return():
    master, lines, due = lakeview_feb.run(False)
    assert lines["4"] == D("32321.50")
    assert lines["5"] == D("2262.51")
    assert lines["6"] == D("16.52")
    assert lines["10"] == D("2326.49")
    n, d_, pct = lakeview_feb.prepared_food_pct()
    assert pct < 75


def test_pinned_experiment_results():
    t = json.loads((CH / "taxability_results.json").read_text())
    s = {k: v["summary"] for k, v in t["sets"].items()}
    assert (s["dev"]["closed"]["right"], s["dev"]["grounded"]["right"],
            s["dev"]["facts_v1"]["right"],
            s["dev"]["facts_v2"]["right"]) == (23, 28, 26, 31)
    assert (s["heldout"]["closed"]["right"],
            s["heldout"]["grounded"]["right"],
            s["heldout"]["facts_v2"]["right"],
            s["heldout"]["facts_v2"]["wrong"]) == (13, 13, 14, 4)
    c = json.loads((CH / "cert_results.json").read_text())["summary"]
    assert c["judge"]["right"] == 10 and c["extract"]["right"] == 12
    e = json.loads((CH / "einvoice_results.json").read_text())
    assert e["summary"]["exact"] == 1
    f = json.loads((CH / "followup_results.json").read_text())
    assert f["summary"]["v2"]["passed"] == 10
    assert f["summary"]["v1"]["unsupported_tokens"] == []


def test_de_sales_lines_from_clean_invoices():
    from datetime import date as _d
    from levy.indirect.de_vat_return import (sales_lines, ustva_due,
                                             zm_due, NotReturnable)
    clean = [inv for _, inv, p in INVOICES if p is None]
    r = sales_lines(clean, services={"NB-2027-0318"})
    assert r["Kz81_base"] == D("18949")
    assert r["Kz81_tax"] == D("3600.34")
    assert r["Kz41"] == D("26500") and r["Kz21"] == D("7200")
    assert [(z.vat_id, z.kind, z.base) for z in r["ZM"]] == [
        ("FR40303265045", "L", D("26500")),
        ("NL853746332B01", "S", D("7200"))]
    assert ustva_due(2027, 3) == _d(2027, 4, 12)    # 10 Apr is a Sat
    assert zm_due(2027, 3) == _d(2027, 4, 26)       # 25 Apr is a Sun
    with pytest.raises(NotReturnable):              # AE not a service
        sales_lines(clean, services=set())
    with pytest.raises(NotReturnable):              # E05 fails BR-CO-15
        sales_lines([INVOICES[4][1]], services=set())
