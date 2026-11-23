"""Lakeview's December 2026 close, end to end: rule proposals for the nine
reconciliation exceptions, validation, a proposal queue where only a person
posts, a rejected proposal (the COFFEE/FEE bug), the evidence pack, a check of
the cover note's figures, and the bank-rules export. No model is called.

    python -m chapters.ch24_bookkeeping_agents.close_dec
"""
import csv
import json
from datetime import date
from pathlib import Path

from levy.bookkeeping.categorise import PayeeRules, export_bank_rules
from levy.bookkeeping.evidence import Pack, check_numbers
from levy.bookkeeping.exceptions import build, rule_propose, validate
from levy.bookkeeping.proposals import ProposalError, Queue, entry_from_lines
from levy.close.recon import Txn, match
from levy.ledger.model import Account, AccountType, Ledger

HERE = Path(__file__).parent
END, LOCKED = date(2026, 12, 31), date(2026, 11, 30)


def ledger():
    led = Ledger()
    rows = list(csv.DictReader(open(HERE.parent / "ch06_books" / "coa.csv")))
    rows.append(dict(code="6145", name="Bank charges", type="expense", parent=""))
    for r in rows:
        led.add_account(Account(r["code"], r["name"], AccountType(r["type"]), r.get("parent") or None))
    led.lock(LOCKED)
    return led


def load(name):
    return [Txn(r["id"], date.fromisoformat(r["date"]), r["amount"], r["text"])
            for r in csv.DictReader(open(HERE / name))]


def as_lines(e, p):
    if isinstance(p["entry"], str):                       # reverse a duplicate payment
        amt = f"{abs(e.book.amount):.2f}"
        return [("1000", amt, "0"), ("5000", "0", amt)] if e.book.amount < 0 else \
               [("4000", amt, "0"), ("1000", "0", amt)]
    return p["entry"]


def main():
    out = []
    say = lambda *a: out.append(" ".join(str(x) for x in a))
    led = ledger()
    bank, book = load("dec_bank.csv"), load("dec_book.csv")
    exc = build(match(bank, book, days=3, tolerance="10.00"), book)
    q = Queue(led)
    say(f"{len(exc)} exceptions")
    for e in exc:
        p = rule_propose(e, END)
        problems = validate(e, p, list(led.accounts), END, LOCKED)
        if problems or not p["entry"]:
            say(f"  {e.id:10} {p['kind']:20} no proposal ({problems or p['why']})")
            continue
        je = entry_from_lines(f"JE-{e.id}", END, f"{p['kind']}: {p['why']}", as_lines(e, p),
                              source=f"rec:{e.id}", evidence=(f"stmt:2026-12#{e.id}",))
        q.propose(f"rec:{e.id}", je, "levy-reconciler", p["why"])
        say(f"  {e.id:10} {p['kind']:20} proposed {[tuple(map(str, l)) for l in p['entry']] if not isinstance(p['entry'], str) else p['entry']}")
    # the write boundary, tested in front of the reader
    for label, f in [
        ("agent approves its own proposal", lambda: q.approve("rec:S101", by="levy-reconciler")),
        ("blank approver", lambda: q.approve("rec:S101", by="")),
        ("same proposal queued twice", lambda: q.propose("rec:S101", q.items["rec:S101"].entry, "levy-reconciler", "again")),
        ("entry dated in the closed November", lambda: q.propose("rec:late", entry_from_lines(
            "JE-late", date(2026, 11, 28), "late fee", [("6145", "25.00", "0"), ("1000", "0", "25.00")],
            "rec:late", ("stmt:2026-11",)), "levy-reconciler", "late")),
        ("entry with no evidence", lambda: q.propose("rec:noev", entry_from_lines(
            "JE-noev", END, "fee", [("6145", "5.00", "0"), ("1000", "0", "5.00")], "rec:noev", ()),
            "levy-reconciler", "fee")),
    ]:
        try:
            f()
            say("  NOT REFUSED:", label)
        except ProposalError as err:
            say(f"  refused: {label}: {err}")
    q.reject("rec:S103", by="Julia Navarro",
             reason="RETURNED ACH from Monon Coffee is a returned customer payment; 'COFFEE' contains 'FEE'")
    owen = entry_from_lines("JE-S103b", END, "returned wholesale payment, Monon Coffee",
                            [("4020", "842.00", "0"), ("1000", "0", "842.00")], "rec:S103",
                            ("stmt:2026-12#S103", "email:monon-2026-12-29"))
    q.propose("rec:S103b", owen, "Owen", "customer's payment returned; re-invoice in January")
    for k in [k for k, p in q.items.items() if p.state == "proposed"]:
        q.approve(k, by="Julia Navarro")
    cash = led.balance("1000", start=date(2026, 12, 1), end=END)
    say(f"posted {sum(p.state == 'approved' for p in q.items.values())}, rejected "
        f"{sum(p.state == 'rejected' for p in q.items.values())}; December cash adjustments {cash}")
    stmt = sum((t.amount for t in bank), 0)
    bk = sum((t.amount for t in book), 0)
    timing = [e for e in exc if rule_propose(e, END)["kind"] in ("deposit_in_transit", "outstanding_payment")]
    t_sum = sum((e.book.amount for e in timing), 0)
    diff = stmt - (bk + cash - t_sum)
    pack = Pack("2026-12",
                dict(statement_balance=f"{stmt:.2f}", book_balance=f"{bk + cash:.2f}",
                     timing=f"{t_sum:.2f}", difference=f"{diff:.2f}",
                     exceptions=len(exc), posted=sum(p.state == "approved" for p in q.items.values()),
                     timing_items=len(timing)),
                [dict(id=e.id, kind=rule_propose(e, END)["kind"],
                      resolution=next((p.state + " " + p.key for p in q.items.values()
                                       if p.key.startswith(f"rec:{e.id}") and p.state == "approved"),
                                      "timing: clears in January" if e in timing else ""))
                 for e in exc],
                [dict(key=p.key, state=p.state, proposer=p.proposer, decided_by=p.decided_by, reason=p.reason)
                 for p in q.items.values()],
                dict(json.loads((HERE / "categorise_results.json").read_text())["summary"]["cascade"]),
                [f"{e.id} {e.book.text} {e.book.amount}" for e in timing])
    say("activity in the period, statement", f"{stmt:.2f}", "books after adjustments", f"{bk + cash:.2f}",
        "timing", f"{t_sum:.2f}", "difference", f"{diff:.2f}")
    say("ready for sign-off:", pack.ready_for_sign_off() or "yes")
    good = ("December reconciled: 9 exceptions, 6 entries posted after review, 3 timing items "
            "clear in January; difference 0.00.")
    bad = good + " Bank fees for the year were about $310."
    for name, note in (("cover note", good), ("cover note with an added claim", bad)):
        say(f"{name}: unsupported figures {check_numbers(note, pack.figures())}")
    (HERE / "evidence_pack_2026-12.md").write_text(pack.to_markdown())
    hist = list(csv.DictReader(open(HERE / "history_2025.csv")))
    rules = PayeeRules.learn(hist, amount_guard=2.0)
    coa = {a.code: a.name for a in led.accounts.values()}
    rows = export_bank_rules(rules, coa)
    with open(HERE / "bank_rules_export.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    say(f"bank rules exported: {len(rows)} (payees coded inconsistently, left out: {len(rules.inconsistent)})")
    (HERE / "close_dec_output.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
