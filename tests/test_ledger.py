import json
from datetime import date
from pathlib import Path

import pytest

from levy.core.money import D
from levy.ledger.adapters import from_qbo_journal, from_tally_voucher, from_xero_journal
from levy.ledger.booktax import M1, Difference, meals_disallowance
from levy.ledger.model import (Account, AccountType, JournalEntry, Ledger, LedgerError,
                               Line, Status)
from levy.ledger.taxmap import MappingError, Mapping, gaps, tax_lines

FIX = Path(__file__).parents[1] / "chapters/ch06_books/fixtures"


def small():
    led = Ledger()
    for code, t in [("1000", "asset"), ("2000", "liability"), ("3000", "equity"),
                    ("4000", "income"), ("5000", "expense")]:
        led.add_account(Account(code, code, AccountType(t)))
    return led


def test_unbalanced_entry_refused():
    led = small()
    with pytest.raises(LedgerError, match="unbalanced"):
        led.post(JournalEntry("x", date(2025, 1, 2), "bad",
                              [Line("1000", debit="100"), Line("4000", credit="99.99")]))


def test_float_refused():
    with pytest.raises(TypeError):
        Line("1000", debit=100.0)


def test_line_is_debit_or_credit():
    with pytest.raises(ValueError):
        Line("1000", debit="1", credit="1")


def test_post_and_balances_and_tb():
    led = small()
    led.post(JournalEntry("a", date(2025, 1, 2), "sale",
                          [Line("1000", debit="500"), Line("4000", credit="500")]))
    led.post(JournalEntry("b", date(2025, 1, 3), "flour",
                          [Line("5000", debit="120"), Line("2000", credit="120")]))
    assert led.balance("1000") == D("500") and led.balance("4000") == D("500")
    assert led.balance("2000") == D("120")
    assert led.tb_ties()


def test_reverse_not_edit_and_lock():
    led = small()
    led.post(JournalEntry("a", date(2025, 1, 2), "sale",
                          [Line("1000", debit="500"), Line("4000", credit="500")]))
    led.reverse("a", date(2025, 1, 5), "duplicate")
    assert led.balance("1000") == 0
    led.lock(date(2025, 1, 31))
    with pytest.raises(LedgerError, match="closed"):
        led.post(JournalEntry("c", date(2025, 1, 20), "late",
                              [Line("1000", debit="1"), Line("4000", credit="1")]))


def test_lifecycle_rules():
    je = JournalEntry("a", date(2025, 1, 2), "x", [Line("1000", debit="1"), Line("4000", credit="1")])
    je.move(Status.POSTED)
    je.move(Status.RECONCILED)
    with pytest.raises(LedgerError):
        je.move(Status.DRAFT)


def test_unapproved_mapping_blocks_tax_lines():
    led = small()
    led.post(JournalEntry("a", date(2025, 1, 2), "sale",
                          [Line("1000", debit="500"), Line("4000", credit="500")]))
    maps = {"1000": Mapping("1000", "BS", "rule", "RK"),
            "4000": Mapping("4000", "1a", "model:x")}
    assert gaps(led, maps, date(2025, 1, 1), date(2025, 12, 31)) == ["4000 4000: proposed by model:x, not approved"]
    with pytest.raises(MappingError):
        tax_lines(led, maps, date(2025, 1, 1), date(2025, 12, 31))
    maps["4000"] = Mapping("4000", "1a", "model:x", "RK")
    assert tax_lines(led, maps, date(2025, 1, 1), date(2025, 12, 31))["22"] == D("500")


def test_m1_and_meals():
    assert meals_disallowance("2272.47") == D("1136.24")
    m = M1(D("63751.53"), [Difference("meals", D("1136.24"), "permanent", "3b", ""),
                           Difference("pen", D("214"), "permanent", "3other", ""),
                           Difference("bookdep", D("18171"), "temporary", "3a", ""),
                           Difference("taxdep", D("51804"), "temporary", "6a", "")]).lines()
    assert m["1"] == D("63752") and m["8"] == D("31469")


def test_lakeview_end_to_end():
    from chapters.ch06_books import lakeview as lv
    led = lv.load_ledger()
    assert led.tb_ties(lv.FY1)
    from levy.ledger.statements import balance_sheet
    assert balance_sheet(led, lv.FY1, lv.FY0)["balances"]


def test_adapters():
    qbo = from_qbo_journal(json.loads((FIX / "qbo_journalentry.json").read_text()),
                           {"61": "6190", "15": "1510"})
    assert qbo.balanced() and qbo.source == "qbo:JournalEntry/187"
    xero = from_xero_journal(json.loads((FIX / "xero_journal.json").read_text()),
                             {"695": "6195", "090": "1000"})
    assert xero.balanced() and xero.lines[0].debit == D("214")
    tally = from_tally_voucher((FIX / "tally_vouchers.xml").read_text(),
                               {"Rent": "6100", "TDS Payable 194-I": "2300", "HDFC Current A/c": "1000"})
    assert len(tally) == 1 and tally[0].balanced() and tally[0].totals()[0] == D("185000")


def test_mgmt():
    from chapters.ch06_books.mgmt import abc_cost, breakeven_units, irr, npv
    assert round(breakeven_units("118000", "11.40", "6.95")) == 26517
    flows = [D("-41500")] + [D("14200")] * 5 + [D("17200")]
    assert abs(npv(irr(flows), flows)) < D("0.001")
    assert abc_cost({"d": ("100", "10")}, {"d": 3}) == D("30.00")


def test_lakeview_section_179_separately_stated():
    """S corp: s.179 goes to Schedule K line 11, not page 1 line 14."""
    from datetime import date as _d
    from dataclasses import replace
    from chapters.ch06_books import lakeview as lv
    from levy.ledger.taxmap import load_mappings, tax_lines
    from levy.ledger.booktax import meals_disallowance
    led = lv.load_ledger()
    maps = load_mappings(lv.HERE / "mapping.csv")
    maps["6195"] = replace(maps["6195"], approved_by="RK", approved_on=_d(2026, 7, 13))
    lv.clear_suspense(led)
    del maps["6999"]
    led.accounts.pop("6999")
    adj = {"14": lv.MACRS - led.balance("6190", lv.FY0, lv.FY1), "K11": lv.SECTION_179,
           "20": -meals_disallowance(led.balance("6150", lv.FY0, lv.FY1))}
    t = tax_lines(led, maps, lv.FY0, lv.FY1, adj)
    assert t["14"] == 12904 and t["K11"] == 38900 and t["22"] == 72557
    assert t["22"] + t["K4"] - t["K11"] - t["K12a"] == 31469
