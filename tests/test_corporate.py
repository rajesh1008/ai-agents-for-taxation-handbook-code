"""Chapter 12: provision, withholding, transfer pricing, Pillar Two."""
from decimal import Decimal

import pytest

from levy.core.money import D
from levy.corporate.provision import TempDiff, deferred_expense, rate_reconciliation
from levy.corporate.tp import percentile, us_range, india_range, adjustment
from levy.corporate.withholding import TreatyDocs, india_tds, india_surcharge, us_fdap
from levy.corporate.pillar2 import (in_scope, sbie, jurisdiction_topup,
                                    transitional_safe_harbour)
from levy.rules.ty2025 import OutOfScope
from chapters.ch12_corporate_international import (northbridge_provision, cross_border,
                                                   india_tp, project_fjord)

V9 = [D(x) for x in "6.8 8.9 9.7 10.4 11.2 12.5 13.1 14.6 17.3".split()]
DOCS = TreatyDocs(True, True, True, True)


def test_asset_book_over_tax_is_dtl():
    assert TempDiff("fa", "asset", D(100), D(60)).deferred(D("0.21")) == D("8.40")


def test_accrued_liability_is_dta():
    assert TempDiff("bonus", "liability", D(100), D(0)).deferred(D("0.21")) == D("-21.00")


def test_deferred_expense_includes_valuation_allowance():
    o = [TempDiff("fa", "asset", D(100), D(100))]
    c = [TempDiff("fa", "asset", D(200), D(100))]
    assert deferred_expense(o, c, D("0.21"), D(5)) == D("26.00")


def test_rate_rec_reports_unexplained():
    r = rate_reconciliation(D(1000), D("0.21"), [("x", D(10))], D(225))
    assert r["unexplained"] == D(5)


def test_northbridge_provision_ties():
    r = northbridge_provision.run(verbose=False)
    assert r["taxable income"] == D(3_280_000)
    assert r["federal current"] == D("463800.00")
    assert r["federal deferred"] == D("159600.00")
    assert r["total"] == D("1339206.40")
    assert r["rec"]["unexplained"] == 0


def test_ftc_limited_to_us_tax_on_branch():
    r = northbridge_provision.run(verbose=False)
    assert r["FTC"] == D("105000") and r["excess FTC (VA)"] == D("20000")


def test_percentile_whole_number_position_averages():
    v8 = V9[:8]
    assert percentile(v8, D("0.25")) == D("9.3")
    assert percentile(v8, D("0.5")) == D("10.8")


def test_ranges_nine_comparables():
    assert us_range(V9) == {"low": D("9.7"), "median": D("11.2"), "high": D("13.1")}
    assert india_range(V9) == {"low": D("10.4"), "median": D("11.2"), "high": D("12.5")}


def test_india_range_needs_six():
    with pytest.raises(OutOfScope):
        india_range(V9[:5])


def test_in_range_no_adjustment():
    r = adjustment(D("11.0"), india_range(V9), D(100))
    assert r["in range"] and r["adjustment"] == 0


def test_excess_margin_not_reduced_in_india():
    r = adjustment(D("15.0"), india_range(V9), D(100))
    assert not r["in range"] and r["adjustment"] == 0


def test_northbridge_india_adjustment():
    r = india_tp.run(verbose=False)
    assert r["adj"]["adjustment"] == D(12_600_000)
    assert r["tax"] == D(3_171_168)


def test_surcharge_bands():
    assert india_surcharge(D(5_000_000)) == 0
    assert india_surcharge(D(50_000_000)) == D("0.02")
    assert india_surcharge(D(200_000_000)) == D("0.05")


def test_treaty_rate_with_documents():
    r = india_tds(D(1_000_000), "fts", "DE", D(50_000_000), DOCS)
    assert r["rate"] == D("0.10") and r["tds"] == D(100_000)


def test_act_rate_when_form_41_missing():
    r = india_tds(D(1_000_000), "fts", "DE", D(50_000_000),
                  TreatyDocs(True, False, True, True))
    assert r["rate"] == D("0.212160") and "Form 41" in r["missing"]


def test_act_rate_used_when_lower_than_treaty():
    # no surcharge, small payee: Act 20.8% beats US treaty dividend 25%
    r = india_tds(D(100), "dividend", "US", D(0), DOCS)
    assert r["basis"] == "Act" and r["rate"] == D("0.208")


def test_us_royalty_withholding():
    assert us_fdap(D(300_000), "royalty", "DE", True, True)["withholding"] == 0
    assert us_fdap(D(300_000), "royalty", "DE", True, False)["rate"] == D("0.30")


def test_cross_border_script():
    out = cross_border.run(verbose=False)
    assert out["Form 41 not yet filed"]["tds"] == D(5_091_840)


def test_scope_two_of_four_years():
    assert in_scope([D(700_000_000), D(760_000_000), D(800_000_000), D(0)])
    assert not in_scope([D(760_000_000), D(0), D(0), D(0)])


def test_sbie_transition_rates():
    assert sbie(2026, D(1000), D(1000)) == D("168.000")
    assert sbie(2025, D(1000), D(1000)) == D("172.000")


def test_topup_with_and_without_qdmtt():
    r = jurisdiction_topup(2026, D(10_000_000), D(900_000), D(3_000_000), D(5_000_000))
    assert r["topup"] == D("560880.000")
    r = jurisdiction_topup(2026, D(10_000_000), D(900_000), D(3_000_000), D(5_000_000),
                           qdmtt=D(560_880))
    assert r["topup"] == 0


def test_no_topup_at_or_above_15():
    assert jurisdiction_topup(2025, D(100), D(15), D(0), D(0))["topup"] == 0


def test_loss_jurisdiction():
    assert jurisdiction_topup(2025, D(-5), D(0), D(0), D(0))["etr"] is None


def test_safe_harbour_simplified_etr_threshold_rises():
    a = transitional_safe_harbour(2025, D(50_000_000), D(10_000_000),
                                  D(1_650_000), D(0))
    b = transitional_safe_harbour(2026, D(50_000_000), D(10_000_000),
                                  D(1_650_000), D(0))
    assert a["passes"] and not b["passes"]


def test_project_fjord():
    out = project_fjord.run(verbose=False)
    assert not out["northbridge alone in scope"] and out["halvorsen group in scope"]
    assert all(out[j]["topup"] == 0 for j in ("United States", "India", "Germany"))


def test_ncti_out_of_scope_and_flags():
    from levy.corporate.provision import ncti, cfc_flags
    with pytest.raises(OutOfScope):
        ncti()
    flags = cfc_flags({"India": D("0.2517"), "Lowco": D("0.10")})
    assert len(flags) == 1 and flags[0].startswith("Lowco")


def test_experiment_parser_takes_last_answer():
    from chapters.ch12_corporate_international.ask_corporate import parse, close
    txt = 'first {"answer": [1]} ... final\n{"answer": [159600]}'
    assert parse(txt) == [159600] and close(159600, D(159600))
