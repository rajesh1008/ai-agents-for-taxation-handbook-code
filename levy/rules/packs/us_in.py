"""Indiana Form IT-40, core lines, tax years 2025 and 2026.

Builds on the US federal pack: Indiana starts from federal adjusted gross
income (Form 1040 line 11a). Scope: add-backs and deductions are entered
as totals from Schedules 1 and 2; exemptions follow Schedule 3; state tax
at the flat rate; county tax at the county of residence's rate on the
same base (Schedule CT-40), for counties whose rate has been entered.
"""
from __future__ import annotations

from datetime import date

from ...core.money import D
from ..factgraph import Add, Const, Dep, If, Lookup, Mul, Round, Sub
from ..pack import Param, RulePack, register

MAX_DEPENDENTS = 6


def _build(pk: RulePack, d):
    F = "Indiana IT-40 (%d)" % pk.year
    w, dv = d.writable, d.derived
    w("/in/addBacks", "dollar", source=F + " line 2 (Schedule 1)")
    w("/in/deductions", "dollar", source=F + " line 4 (Schedule 2)")
    w("/in/spouse", "bool", source=F + " Schedule 3 line 1")
    w("/in/dependents", "int", source=F + " Schedule 3 line 2")
    w("/in/county", "enum", choices=tuple(pk.p("county_rates")),
      source="County of residence on 1 January (Schedule CT-40)")
    for i in range(1, MAX_DEPENDENTS + 1):
        w(f"/in/dependent{i}/additional", "bool",
          source=F + " Schedule 3 line 4: qualifying dependent child")
    one, zero = Const(1), Const(0)
    # dependent i is only asked about if there are at least i dependents
    n_add = Add([If(_has(i), If(Dep(f"/in/dependent{i}/additional"), one,
                                zero), zero)
                 for i in range(1, MAX_DEPENDENTS + 1)])
    ex = pk.p("exemption")
    dv("/in/exemptions", "dollar", Add([
        Const(ex), If(Dep("/in/spouse"), Const(ex), Const(D(0))),
        Mul(Dep("/in/dependents"), Const(ex)),
        Mul(n_add, Const(pk.p("child_additional")))]),
       F + " Schedule 3; " + pk.src("exemption"))
    dv("/in/line7", "dollar", Sub(Add([Dep("/line11a"), Round(Dep("/in/addBacks"))]),
                                  Add([Round(Dep("/in/deductions")),
                                       Dep("/in/exemptions")]), floor_zero=True),
       F + " line 7, Indiana adjusted gross income")
    dv("/in/stateTax", "dollar", Round(Mul(Dep("/in/line7"), Const(pk.p("rate")))),
       F + " line 8; " + pk.src("rate"))
    dv("/in/countyTax", "dollar", Round(Mul(Dep("/in/line7"), Lookup(
        pk.p("county_rates"), Dep("/in/county"), pk.src("county_rates")))),
       "Schedule CT-40; " + pk.src("county_rates"))


def _has(i):
    from ..factgraph import Cmp
    return Cmp(Dep("/in/dependents"), ">=", Const(i))


register(RulePack(
    "us-in", 2025, "Indiana IT-40 core, 2025", date(2025, 1, 1), date(2025, 12, 31),
    dict(rate=Param(D("0.03"), "Indiana DOR Departmental Notice #1; IT-40 (2025) line 8"),
         exemption=Param(D(1000), "IT-40 (2025) Schedule 3"),
         child_additional=Param(D(1500), "IT-40 (2025) Schedule 3"),
         county_rates=Param({"Hamilton": D("0.011")},
                            "County Tax Schedule for Full-Year Indiana Residents (2025)")),
    _build, requires=["us:2025"]))

register(RulePack(
    "us-in", 2026, "Indiana IT-40 core, 2026", date(2026, 1, 1), date(2026, 12, 31),
    dict(rate=Param(D("0.0295"), "Indiana DOR, Rates, Fees & Penalties (2026 rate)"),
         exemption=Param(D(1000), "IT-40 (2025) Schedule 3; 2026 not yet published"),
         child_additional=Param(D(1500), "IT-40 (2025) Schedule 3; 2026 not yet published"),
         county_rates=Param({"Hamilton": D("0.011")},
                            "Indiana DOR Departmental Notice #1 Effective Oct. 1, 2026 (R47/10-26); rate unchanged from Jan. 1, 2026")),
    _build, requires=["us:2026"]))
