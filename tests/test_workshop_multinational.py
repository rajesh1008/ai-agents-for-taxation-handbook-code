from decimal import Decimal as D

from chapters.ch65_workshop_multinational import group2026 as G
from chapters.ch65_workshop_multinational.year_run import run_controls
from chapters.ch65_workshop_multinational.faults_exp import FAULTS, key
from chapters.ch65_workshop_multinational import plan_exp
from levy.close.intercompany import ICRecord, tie
from levy.gateway.policy import Request, decide, GROUP_IDENTIFIERS


def test_clean_year_only_unapproved_model():
    refs = {f["ref"] for f in run_controls(*G.faulted(None))}
    assert refs == {"M3"}


def test_every_fault_caught():
    clean = {key(f) for f in run_controls(*G.faulted(None))}
    for fid in FAULTS:
        new = [f for f in run_controls(*G.faulted(fid))
               if key(f) not in clean]
        assert new, fid


def test_intercompany_one_sided_and_currency():
    rs = [ICRecord("X", "A", "B", "USD", D(10), "Q1"),
          ICRecord("Y", "A", "B", "USD", D(10), "Q1"),
          ICRecord("Y", "B", "A", "EUR", D(9), "Q1")]
    codes = {f.code for f in tie(rs)}
    assert codes == {"ONE-SIDED", "CURRENCY"}


def test_pan_blocked_only_with_group_identifiers():
    r = Request("categorise", "grok-4.20-0309-non-reasoning", "global",
                "vendor PAN ABCPD1234K", unit="NB", kind="client",
                stage="prep", system="levy")
    assert decide(r).allow
    assert not decide(r, identifiers=GROUP_IDENTIFIERS).allow


def test_pricing_policies():
    rng = plan_exp.india_range(plan_exp.COMPS)
    a = plan_exp.policy(plan_exp.OLD, rng, priced=False)
    b = plan_exp.policy(rng["median"], rng)
    assert a["india_extra_tax_rs"] == b["india_extra_tax_rs"] == 3171168
    assert b["group_net_cost_rs"] == 525168


def test_stale_indian_forms_restated():
    from chapters.ch65_workshop_multinational.obligations_exp import (
        restate)
    r = restate(["26Q", "3CEB", "15CA/15CB", "assessment year"])
    assert r == {"26Q": "Form 140", "3CEB": "Form 48",
                 "15CA/15CB": "Forms 145 and 146"}


def test_intercompany_amount_period_and_price():
    # Chapter 66: Experiment 2 found no test of AMOUNT; this is it.
    from levy.close.intercompany import ICRecord, tie
    from levy.core.money import D
    rs = [ICRecord("X1", "IND", "INC", "USD", D("1306800"), "2026-Q4"),
          ICRecord("X1", "INC", "IND", "USD", D("1300000"), "2027-Q1")]
    codes = [f.code for f in tie(rs, {"X1": D("1306800")})]
    assert codes == ["AMOUNT", "PERIOD"]
    ok = [ICRecord("X2", "A", "B", "INR", D("100"), "Q"),
          ICRecord("X2", "B", "A", "INR", D("100.50"), "Q")]
    assert tie(ok, {"X2": D("100")}) == []
