from datetime import date

from levy.close.cleanup import apply_rules, payee_rules
from levy.close.gates import Close, GateState
from levy.close.recon import Txn, match, report
from levy.core.money import D


def T(i, d, a, t=""):
    return Txn(i, date(2026, 6, d), a, t)


def test_exact_then_batch_then_suggest():
    bank = [T("b1", 3, "-7400.00", "RENT"), T("b2", 5, "2310.40", "SQUARE"),
            T("b3", 20, "-118.00", "LOAN INT")]
    book = [T("k1", 2, "-7400.00", "Rent"), T("k2", 3, "1200.00"), T("k3", 4, "1110.40"),
            T("k4", 12, "-118.00", "Interest")]
    r = match(bank, book)
    kinds = {m.kind: m for m in r.matches}
    assert kinds["exact"].book == ("k1",)
    assert set(kinds["batch"].book) == {"k2", "k3"}
    assert r.suggestions and r.suggestions[0].book == ("k4",)   # 8 days apart: suggested, not matched
    assert [t.id for t in r.unmatched_bank] == ["b3"]


def test_recon_always_balances_but_stale_items_make_it_unclean():
    bank = [T("b1", 1, "100.00")]
    book = [T("k1", 1, "100.00"), Txn("dup", date(2026, 5, 1), "-500.00")]
    r = match(bank, book)
    rep = report(r, date(2026, 6, 30), D("1100"), D("600"))
    assert rep.balances
    assert rep.stale == ("dup",) and not rep.reconciled


def test_gates_block_on_missing_evidence_and_dependencies():
    c = Close("2026-06")
    st = c.state()
    assert st["cutoff"] is GateState.BLOCKED and st["lock"] is GateState.WAITING
    for g in c.gates:
        for n in g.needs:
            c.attach(n, "doc")
    assert c.can_lock()


def test_payee_rules_repeat_history():
    hist = [{"id": "1", "payee": "Target", "account": "Supplies", "date": "2025-12-18", "amount": "-1"},
            {"id": "2", "payee": "Target", "account": "Uncategorized Expense", "date": "2026-03-18", "amount": "-1"}]
    props, unknown = apply_rules(hist, payee_rules(hist))
    assert props == [("2", "Target", "Supplies")] and not unknown


def test_casa_reyes_cleanup_reconciles():
    from chapters.ch07_close import casa_reyes as cr
    bank, books, inj = cr.load()
    from levy.close.cleanup import diagnose
    f = diagnose(books, bank, cr.MONTHS)
    codes = {x.code: set(x.items) for x in f}
    assert codes["DUP"] == set(inj["duplicates"]) and codes["MIS"] == set(inj["missing_cash"])
    fixed, _ = cr.fix(bank, books, f)
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        rows = cr.reconcile_months(bank, fixed, "after")
    assert all(r.reconciled for _, r in rows)
