"""UK VAT on one supply, and the registration test.

Sources: Value Added Tax Act 1994 s.2 (standard rate 20%), s.29A and
Sch. 7A (reduced rate 5%), Sch. 8 (zero rate), Sch. 9 (exempt supplies);
registration threshold GBP 90,000 from 1 April 2024 (VATA 1994 Sch. 1).
"""
from __future__ import annotations

from datetime import date

from ...core.money import D
from ..factgraph import Any_, Cmp, Const, Dep, If, Lookup, Mul, Round
from ..pack import Param, RulePack, register

CATEGORIES = ("standard", "reduced", "zero", "exempt")


def _build(pk, d):
    w, dv = d.writable, d.derived
    w("/vat/category", "enum", choices=CATEGORIES,
      source="Liability of the supply (VATA 1994 Schs. 7A, 8, 9)")
    w("/vat/net", "dollar", source="Value of the supply (GBP)")
    w("/vat/turnover12m", "dollar", source="Taxable turnover, last 12 months")
    w("/vat/expectedNext30", "dollar", source="Expected taxable turnover, next 30 days")
    dv("/vat/rate", "rate", Lookup(pk.p("rates"), Dep("/vat/category"),
                                   pk.src("rates")), pk.src("rates"))
    dv("/vat/vat", "dollar", Round(Mul(Dep("/vat/net"), Dep("/vat/rate")), 2),
       "VAT on the supply")
    dv("/vat/inputTaxRecoverable", "bool",
       Cmp(Dep("/vat/category"), "!=", Const("exempt")),
       "VATA 1994 ss.24-26: input tax attributable to taxable supplies")
    t = Const(pk.p("threshold"))
    dv("/vat/mustRegister", "bool",
       Any_([Cmp(Dep("/vat/turnover12m"), ">", t),
             Cmp(Dep("/vat/expectedNext30"), ">", t)]),
       pk.src("threshold"))


register(RulePack(
    "gb-vat", 2026, "UK VAT on a supply (2026-27)", date(2026, 4, 1), date(2027, 3, 31),
    dict(rates=Param({"standard": D("0.20"), "reduced": D("0.05"),
                      "zero": D(0), "exempt": D(0)},
                     "VATA 1994 s.2, s.29A, Schs. 7A, 8, 9"),
         threshold=Param(D(90000), "VATA 1994 Sch. 1; GBP 90,000 from 1 April 2024")),
    _build))
