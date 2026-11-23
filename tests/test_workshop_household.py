from datetime import date

from levy.core.money import D
from levy.planning.estimates import (required_annual_payment,
                                     penalty_regular, Period)
from levy.planning.project2027 import ordinary_tax
from levy.review.rsu_tie import rsu_tie, vest_income
from levy.controversy.reconcile import InfoReturn, FileFacts, reconcile
from chapters.ch25_preparer.carters2026 import household


def test_2027_brackets_match_rev_proc_2026_35():
    assert ordinary_tax(D(25600)) == D("2560.00")
    assert ordinary_tax(D(104050)) == D("11974.00")
    assert ordinary_tax(D(218250)) == D("37098.00")
    assert ordinary_tax(D(416650)) == D("84714.00")


def test_required_payment_and_penalty():
    req = required_annual_payment(D(55750), D(46207), D(312719))
    assert req.required == D("50175.00") and req.prior_pct == D("1.10")
    due = [date(2026, 4, 15), date(2026, 6, 15), date(2026, 9, 15),
           date(2027, 1, 15)]
    per = [Period(date(2026, 1, 1), date(2027, 12, 31), D("0.07"))]
    p = penalty_regular(req.required, D(43550), due, per, date(2027, 4, 15))
    assert p.underpaid == [D("1656.25"), D("3312.50"), D("4968.75"),
                           D("6625.00")]
    # paying everything with the first installment removes the penalty
    p2 = penalty_regular(req.required, D(43550), due, per,
                         date(2027, 4, 15), [(date(2026, 4, 1), D(7000))])
    assert p2.total == 0


def test_rsu_tie_and_resolution():
    h = household()
    assert vest_income(h) == D("43395.00")
    assert rsu_tie(h)[0].code == "RSU_TIE"
    assert rsu_tie(h, payroll_confirmed=D("43395.00"))[0].code == \
        "RSU_TIE_RESOLVED"


def test_reconcile_basis_rule():
    items = [InfoReturn("B0", "1099-B", "Fidelis", "James", "lot0",
                        D("6624.00"))]
    ff = FileFacts({}, False, {}, basis_adjusted={"Fidelis|lot0": D(0)})
    pos = reconcile(items, ff, {"RETURN": "8949", "VEST": "vest"})
    assert pos[0].rule == "BAS" and not pos[0].agree


def test_every_fault_caught_and_two_need_rollforward():
    from chapters.ch63_workshop_household import faults_exp
    o = faults_exp.run()
    assert o["missed_by_all"] == []
    assert o["missed_by_pre63_controls"] == ["F7", "F14"]
