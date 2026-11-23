"""Financial statements from a Ledger: P&L, balance sheet, indirect cash flow."""
from __future__ import annotations

from datetime import date
from typing import Dict, Optional

from levy.core.money import ZERO
from .model import AccountType, Ledger


def profit_and_loss(led: Ledger, start: date, end: date) -> Dict[str, object]:
    inc = {c: led.balance(c, start, end) for c, a in led.accounts.items()
           if a.type is AccountType.INCOME}
    exp = {c: led.balance(c, start, end) for c, a in led.accounts.items()
           if a.type is AccountType.EXPENSE}
    inc = {k: v for k, v in inc.items() if v}
    exp = {k: v for k, v in exp.items() if v}
    ti, te = sum(inc.values(), ZERO), sum(exp.values(), ZERO)
    return {"income": inc, "expenses": exp, "total_income": ti,
            "total_expenses": te, "net_income": ti - te}


def balance_sheet(led: Ledger, as_of: date, fy_start: date) -> Dict[str, object]:
    """Assets = Liabilities + Equity, with current-year earnings shown in equity."""
    def total(t):
        return {c: led.balance(c, end=as_of) for c, a in led.accounts.items()
                if a.type is t and led.balance(c, end=as_of)}
    assets, liabs, equity = (total(AccountType.ASSET), total(AccountType.LIABILITY),
                             total(AccountType.EQUITY))
    # Earnings before this year are assumed closed into retained earnings already.
    cye = profit_and_loss(led, fy_start, as_of)["net_income"]
    ta = sum(assets.values(), ZERO)
    tl = sum(liabs.values(), ZERO)
    te = sum(equity.values(), ZERO) + cye
    return {"assets": assets, "liabilities": liabs, "equity": equity,
            "current_year_earnings": cye, "total_assets": ta,
            "total_liabilities": tl, "total_equity": te,
            "balances": ta == tl + te}


def cash_flow_indirect(led: Ledger, start: date, end: date, cash: set,
                       investing: set, financing: set) -> Dict[str, object]:
    """Indirect method: net income adjusted by changes in non-cash balance-sheet accounts.

    `cash`, `investing` and `financing` are sets of account codes; every other
    balance-sheet account is treated as operating (working capital, accumulated
    depreciation and so on).
    """
    ni = profit_and_loss(led, start, end)["net_income"]
    sections = {"operating": ni, "investing": ZERO, "financing": ZERO}
    for c, a in led.accounts.items():
        if a.type in (AccountType.INCOME, AccountType.EXPENSE) or c in cash:
            continue
        change = led.balance(c, start, end)
        # an increase in an asset uses cash; an increase in a liability or equity provides it
        effect = -change if a.type is AccountType.ASSET else change
        key = ("investing" if c in investing else
               "financing" if c in financing else "operating")
        sections[key] += effect
    net = sum(sections.values(), ZERO)
    opening = sum((led.balance(c, end=_day_before(start)) for c in cash), ZERO)
    closing = sum((led.balance(c, end=end) for c in cash), ZERO)
    sections.update(net_change=net, opening_cash=opening, closing_cash=closing,
                    ties=(opening + net == closing))
    return sections


def _day_before(d: date) -> date:
    from datetime import timedelta
    return d - timedelta(days=1)
