from decimal import Decimal as D

from chapters.ch64_workshop_small_business import books2026 as B
from chapters.ch64_workshop_small_business.year_run import check
from chapters.ch64_workshop_small_business.faults_exp import FAULTS, run_fault
from chapters.ch64_workshop_small_business.plan_exp import year2027


def test_books_tie_and_return():
    out, _ = B.run(verbose=False)
    assert out["tb_ties"]
    assert out["k"]["1 ordinary"] == D("94122")
    assert out["k"]["11 sec 179"] == D("26665")
    assert out["basis"].gain_on_distribution == 0


def test_before_fixes_findings():
    codes = {f.code for f in check(fixes=False)}
    assert {"LIAB-2100", "2PCT"} <= codes


def test_after_fixes_only_explained_flag():
    assert {f.code for f in check()} == {"REV-4020"}


def test_health_premium_raises_tax_via_qbi():
    out, _ = B.run(verbose=False)
    a, b = out["maya_as_drafted"], out["maya_corrected"]
    assert a["AGI"] == b["AGI"]
    assert b["QBI deduction"] < a["QBI deduction"]
    assert b["tax"] - a["tax"] == D("352")


def test_every_fault_caught():
    clean = {f.code for f in check()}
    for f in FAULTS:
        if f in ("F_HEALTH_W2", "F_STALE_UNFIXED"):
            continue
        assert {x.code for x in run_fault(f)} - clean, f


def test_salary_mix_monotone():
    P = D("173790")
    lo, hi = year2027(P, D(60000)), year2027(P, D(84000))
    assert hi["total tax"] > lo["total tax"]
