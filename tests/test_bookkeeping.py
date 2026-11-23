"""Chapter 24: bookkeeping agents."""
import csv
from datetime import date
from pathlib import Path

import pytest

from chapters.ch24_bookkeeping_agents.close_dec import END, LOCKED, ledger, load
from levy.bookkeeping.categorise import ASK, PayeeRules, Similar, cascade, export_bank_rules, payee_key, score
from levy.bookkeeping.evidence import Pack, check_numbers
from levy.bookkeeping.exceptions import build, rule_propose, validate
from levy.bookkeeping.proposals import ProposalError, Queue, entry_from_lines
from levy.close.recon import match

HERE = Path(__file__).parent.parent / "chapters" / "ch24_bookkeeping_agents"


def rows(name):
    return list(csv.DictReader(open(HERE / name)))


def test_payee_key_drops_numbers_and_noise():
    assert payee_key("SYSCO #4471 INDIANAPOLIS ACH DEBIT") == payee_key("SYSCO #5512 INDIANAPOLIS")


def test_amount_guard_asks_on_outliers_and_rules_make_no_errors():
    hist, txns = rows("history_2025.csv"), rows("bank_2026.csv")
    gold = {t["id"]: t["gold"] for t in txns}
    def run(rules):
        return score([l for l in (rules.label(t) for t in txns) if l], gold)
    plain = run(PayeeRules.learn(hist))
    guarded = run(PayeeRules.learn(hist, amount_guard=2.0))
    assert plain["wrong"] > 0 and guarded["wrong"] == 0


def test_cascade_without_model_sends_the_rest_to_a_person():
    hist, txns = rows("history_2025.csv"), rows("bank_2026.csv")
    rules = PayeeRules.learn(hist, amount_guard=2.0)
    labels = cascade(txns, rules, Similar(hist), model_labels={})
    s = score(labels, {t["id"]: t["gold"] for t in txns})
    assert s["wrong"] == 0 and s["auto"] + s["asked"] == len(txns)


def test_inconsistent_payees_are_asked_and_not_exported():
    rules = PayeeRules.learn(rows("history_2025.csv"), amount_guard=2.0)
    exported = {r["description_contains"] for r in export_bank_rules(rules, {})}
    assert rules.inconsistent and not exported & set(rules.inconsistent)


def exceptions():
    bank, book = load("dec_bank.csv"), load("dec_book.csv")
    return build(match(bank, book, days=3, tolerance="10.00"), book)


def test_validate_rejects_entries_on_timing_items_and_plugs():
    ex = {e.id: e for e in exceptions()}
    accts = list(ledger().accounts)
    dit = ex["K101"]
    assert validate(dit, dict(kind="deposit_in_transit", entry=[("1000", "1240", "0"), ("4020", "0", "1240")]),
                    accts, END, LOCKED)
    fee = ex["S101"]
    assert validate(fee, dict(kind="bank_only", entry=[("6999", "25", "0"), ("1000", "0", "25")]), accts, END)
    assert validate(fee, dict(kind="bank_only", entry=[("6145", "25", "0"), ("2000", "0", "25")]), accts, END)


def test_validate_cannot_catch_a_wrong_but_valid_entry():
    """COFFEE contains FEE: the rule calls a returned payment a bank fee and it passes."""
    e = {e.id: e for e in exceptions()}["S103"]
    p = rule_propose(e, END)
    assert p["kind"] == "bank_only" and validate(e, p, list(ledger().accounts), END, LOCKED) == []


def _entry(eid="JE1", on=END, ev=("stmt",)):
    return entry_from_lines(eid, on, "fee", [("6145", "25.00", "0"), ("1000", "0", "25.00")], "rec:x", ev)


def test_only_a_named_person_other_than_the_proposer_posts():
    q = Queue(ledger())
    q.propose("rec:S101", _entry(), "levy-reconciler", "fee")
    for who in ("levy-reconciler", "levy-bookkeeper", ""):
        with pytest.raises(ProposalError):
            q.approve("rec:S101", by=who)
    assert not q.ledger.entries
    q.approve("rec:S101", by="Julia Navarro")
    assert "JE1" in q.ledger.entries
    with pytest.raises(ProposalError):
        q.approve("rec:S101", by="Julia Navarro")


def test_person_cannot_approve_own_proposal_and_rejection_needs_reason():
    q = Queue(ledger())
    q.propose("rec:a", _entry(), "Owen", "fee")
    with pytest.raises(ProposalError):
        q.approve("rec:a", by="Owen")
    with pytest.raises(ProposalError):
        q.reject("rec:a", by="Julia Navarro", reason=" ")


def test_queue_refuses_duplicates_closed_periods_and_missing_evidence():
    q = Queue(ledger())
    q.propose("rec:a", _entry(), "levy-reconciler", "fee")
    with pytest.raises(ProposalError):
        q.propose("rec:a", _entry("JE2"), "levy-reconciler", "fee")
    with pytest.raises(ProposalError):
        q.propose("rec:b", _entry("JE3", on=date(2026, 11, 20)), "levy-reconciler", "fee")
    with pytest.raises(ProposalError):
        q.propose("rec:c", _entry("JE4", ev=()), "levy-reconciler", "fee")


def test_close_walkthrough_ties_and_pack_is_ready():
    from chapters.ch24_bookkeeping_agents import close_dec
    close_dec.main()
    text = (HERE / "close_dec_output.txt").read_text()
    assert "difference 0.00" in text and "ready for sign-off: yes" in text
    assert text.count("refused:") == 5 and "NOT REFUSED" not in text


def test_check_numbers_flags_figures_not_in_the_records():
    pack = Pack("2026-12", dict(statement_balance="100.00", book_balance="100.00", difference="0.00"),
                [dict(id="S1", kind="bank_only", resolution="approved")], [], {}, [])
    assert pack.ready_for_sign_off() == []
    assert check_numbers("Balance 100.00, difference 0.00.", pack.figures()) == []
    assert check_numbers("Fees were about $310.", pack.figures()) == ["$310."]
