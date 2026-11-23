"""Year-end controls for a small S corporation (Chapter 64).

Each control compares the books, or the return drawn from them, with a
piece of evidence that did not come from the books: the lender's
statement, the payroll provider's reports, the sales tax returns as
filed, the fixed-asset register, the owner's signed answers, last year's
closing basis. A control that compares the books with themselves finds
nothing, so every check here names its outside evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Callable, Dict, List

from ..core.money import D, ZERO

DE_MINIMIS = D(2500)          # Reg. 1.263(a)-1(f), taxpayer without an AFS
EXPENSE_ACCOUNTS_FOR_ASSETS = {"6120", "6130", "6210", "5000", "5010"}


@dataclass(frozen=True)
class Finding:
    control: str
    code: str
    message: str
    amount: Decimal = ZERO


def _bal(led, acct, start, end, credit=False):
    b = led.balance(acct, start, end)
    return -b if credit else b


def tb_ties(led, ev, ctx):
    return [] if led.tb_ties(ctx["end"]) else [
        Finding("tb", "TB", "trial balance does not tie")]


def mapping_gate(led, ev, ctx):
    return [Finding("mapping", "MAP", f"account {g} has no approved mapping")
            for g in ctx["gaps"]]


def liability_roll(led, ev, ctx):
    out = []
    for acct, expected, label in (
            ("2100", ev["st103_december"], "sales tax: December ST-103"),
            ("2200", ev["payroll_liability_report"], "payroll liability report"),
            ("2500", ev["lender_balance"], "lender statement")):
        book = led.balance(acct, None, ctx["end"])
        if abs(book - expected) > 1:
            out.append(Finding("liability_roll", f"LIAB-{acct}",
                               f"{acct} is {book}; {label} says {expected}",
                               book - expected))
    for acct, expected, label in (
            ("1300", ev.get("supplier_credit"), "supplier statement"),):
        if expected is None:
            continue
        book = led.balance(acct, None, ctx["end"])
        if abs(book - expected) > 1:
            out.append(Finding("liability_roll", f"PREPAID-{acct}",
                               f"{acct} is {book}; {label} says {expected}",
                               book - expected))
    return out


def sales_tax_tie(led, ev, ctx):
    credits = sum((l.credit for je in led.entries.values()
                   if ctx["start"] <= je.date <= ctx["end"]
                   for l in je.lines if l.account == "2100"
                   and "Opening" not in je.memo
                   and je.source != "adjusting"), ZERO)
    filed = ev["st103_total"]
    if abs(credits - filed) > 1:
        return [Finding("sales_tax", "STAX",
                        f"tax booked {credits} vs ST-103s filed {filed}",
                        credits - filed)]
    return []


def payroll_tie(led, ev, ctx):
    wages = _bal(led, "6000", ctx["start"], ctx["end"]) + \
        _bal(led, "6010", ctx["start"], ctx["end"])
    out = []
    if abs(wages - ev["w3_box5"]) > 1:
        out.append(Finding("payroll", "W3", f"book wages {wages} vs W-3 "
                           f"box 5 {ev['w3_box5']}", wages - ev["w3_box5"]))
    return out


def shareholder_benefits(led, ev, ctx):
    """2% shareholder health premiums belong in W-2 box 1 (Notice 2008-1;
    Rev. Rul. 91-26), and not in boxes 3 and 5."""
    out = []
    for name, prem in ev["shareholder_premiums"].items():
        w2 = ev["w2"][name]
        expected = w2["box5"] - w2["deferrals"] + prem
        if prem and abs(w2["box1"] - expected) > 1:
            out.append(Finding("shareholder_benefits", "2PCT",
                               f"{name}: box 1 {w2['box1']} should be "
                               f"{expected} with {prem} of premiums",
                               expected - w2["box1"]))
    return out


def capitalisation(led, ev, ctx):
    out = []
    for je in led.entries.values():
        if not ctx["start"] <= je.date <= ctx["end"] or je.source == "adjusting":
            continue
        for l in je.lines:
            if l.account in EXPENSE_ACCOUNTS_FOR_ASSETS and \
                    l.debit > DE_MINIMIS and je.source == "bank" and \
                    "Suppliers" not in je.memo and "Overheads" not in je.memo:
                out.append(Finding("capitalisation", "CAP",
                                   f"{je.id} {je.memo}: {l.debit} expensed "
                                   f"above the de minimis {DE_MINIMIS}",
                                   l.debit))
    return out


def asset_register_tie(led, ev, ctx):
    out = []
    adds = _bal(led, "1500", ctx["start"], ctx["end"])
    if abs(adds - ev["register_additions"]) > 1:
        out.append(Finding("asset_register", "FA",
                           f"1500 additions {adds} vs register "
                           f"{ev['register_additions']}",
                           ev["register_additions"] - adds))
    k11 = ctx["k"].get("11 sec 179", ZERO)
    if abs(k11 - ev["register_179"]) > 1:
        out.append(Finding("asset_register", "179",
                           f"K-11 {k11} vs section 179 elected in register "
                           f"{ev['register_179']}", ev["register_179"] - k11))
    return out


def m1_check(led, ev, ctx):
    meals = _bal(led, "6150", ctx["start"], ctx["end"])
    pen = _bal(led, "6195", ctx["start"], ctx["end"])
    want = (meals * D("0.5")).quantize(D(1)) + pen
    got = ctx["k"].get("16c nondeductible", ZERO)
    if abs(want - got) > 1:
        return [Finding("m1", "M1", f"nondeductible {got} vs meals 50% plus "
                        f"penalties {want}", want - got)]
    return []


def answer_sheet_tie(led, ev, ctx):
    """The owner's signed answers on the ASK lines against what was posted."""
    posted: Dict[str, Decimal] = {}
    for je in led.entries.values():
        if je.memo.startswith("Resolve") and je.source == "adjusting":
            for l in je.lines:
                if l.debit:
                    posted[l.account] = posted.get(l.account, ZERO) + l.debit
    out = []
    for acct, amt in ev["answer_sheet"].items():
        if abs(posted.get(acct, ZERO) - amt) > 1:
            out.append(Finding("answer_sheet", f"ASK-{acct}",
                               f"{acct}: posted {posted.get(acct, ZERO)} vs "
                               f"signed answers {amt}",
                               posted.get(acct, ZERO) - amt))
    return out


def basis_gate(led, ev, ctx):
    out = []
    if abs(ctx["opening_basis"] - ev["prior_closing_basis"]
           - ev["contributions"]) > 1:
        out.append(Finding("basis", "BASIS-OPEN",
                           f"opening basis {ctx['opening_basis']} vs prior "
                           f"closing {ev['prior_closing_basis']} plus "
                           f"contributions {ev['contributions']}"))
    if ctx["basis"].gain_on_distribution > 0:
        out.append(Finding("basis", "BASIS-GAIN",
                           "distributions exceed basis",
                           ctx["basis"].gain_on_distribution))
    return out


def revenue_analytic(led, ev, ctx):
    out = []
    for acct, prior in ev["prior_revenue"].items():
        now = _bal(led, acct, ctx["start"], ctx["end"])
        if prior and abs(now / prior - 1) > D("0.15"):
            out.append(Finding("analytic", f"REV-{acct}",
                               f"{acct} moved {now / prior - 1:.0%} on 2025",
                               now - prior))
    return out


def order_tie(led, ev, ctx):
    """Every special order bought for (a large one-off supplier bill)
    has its sales invoice in the books."""
    memos = " ".join(je.memo for je in led.entries.values())
    return [Finding("order_tie", "ORDER", f"{inv}: invoice for {amt} "
                    "not found in the books", amt)
            for inv, amt in ev["special_orders"].items() if inv not in memos]


def reasonable_comp(led, ev, ctx):
    comp = _bal(led, "6000", ctx["start"], ctx["end"])
    ordinary = ctx["k"].get("1 ordinary", ZERO)
    if comp == 0 or comp < D("0.35") * (comp + ordinary):
        return [Finding("reasonable_comp", "COMP",
                        f"officer pay {comp} against ordinary {ordinary}")]
    return []


CONTROLS: Dict[str, Callable] = {
    "tb": tb_ties, "mapping": mapping_gate, "liability_roll": liability_roll,
    "sales_tax": sales_tax_tie, "payroll": payroll_tie,
    "shareholder_benefits": shareholder_benefits,
    "capitalisation": capitalisation, "asset_register": asset_register_tie,
    "m1": m1_check, "answer_sheet": answer_sheet_tie, "basis": basis_gate,
    "analytic": revenue_analytic, "order_tie": order_tie, "reasonable_comp": reasonable_comp,
}


def run_all(led, ev, ctx, only=None) -> List[Finding]:
    out = []
    for name, fn in CONTROLS.items():
        if only is None or name in only:
            out.extend(fn(led, ev, ctx))
    return out
