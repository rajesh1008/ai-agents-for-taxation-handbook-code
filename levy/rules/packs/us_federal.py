"""US federal Form 1040, lines 1a to 16, tax years 2025, 2026 and 2027.

Sources: Rev. Proc. 2024-40 (2025), Rev. Proc. 2025-32 (2026) and
Rev. Proc. 2026-35 (2027, released November 2026) for the
rate tables, capital gain thresholds and standard deduction amounts; the
2025 standard deduction as amended by Public Law 119-21; Form 1040 (2025)
and its instructions for the line structure and the Tax Table rule.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from ...core.money import D, ZERO, whole_dollars
from ..factgraph import (Add, Call, Cmp, Const, Default, Dep, Exc, If, Lookup,
                         Max, Min, Mul, Round, Sub, FactDictionary, Any_, All)
from ..pack import Param, RulePack, register

STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
INF = Decimal("1e15")


def _b(*uppers):
    rates = ["0.10", "0.12", "0.22", "0.24", "0.32", "0.35", "0.37"]
    return [(D(u), D(r)) for u, r in zip(list(uppers) + [INF], rates)]


RP2440 = "Rev. Proc. 2024-40"
RP2532 = "Rev. Proc. 2025-32"
RP2635 = "Rev. Proc. 2026-35"

YEARS = {
    2025: dict(
        brackets=Param({
            "mfj": _b(23850, 96950, 206700, 394600, 501050, 751600),
            "hoh": _b(17000, 64850, 103350, 197300, 250500, 626350),
            "single": _b(11925, 48475, 103350, 197300, 250525, 626350),
            "mfs": _b(11925, 48475, 103350, 197300, 250525, 375800),
        }, RP2440 + " s.2.01, Tables 1-4"),
        std=Param({"single": D(15750), "mfs": D(15750), "mfj": D(31500),
                   "qss": D(31500), "hoh": D(23625)},
                  "IRC 63(c)(2) as amended by Pub. L. 119-21; Form 1040 (2025)"),
        dep_floor=Param(D(1350), RP2440 + " s.2.15(2)"),
        dep_addon=Param(D(450), RP2440 + " s.2.15(2)"),
        aged_blind=Param(D(1600), RP2440 + " s.2.15(3)"),
        aged_blind_unmarried=Param(D(2000), RP2440 + " s.2.15(3)"),
        cg=Param({"mfj": (D(96700), D(600050)), "qss": (D(96700), D(600050)),
                  "mfs": (D(48350), D(300000)), "hoh": (D(64750), D(566700)),
                  "single": (D(48350), D(533400))}, RP2440 + " s.2.03"),
        table_limit=Param(D(100000), "Form 1040 instructions (2025), line 16"),
    ),
    2026: dict(
        brackets=Param({
            "mfj": _b(24800, 100800, 211400, 403550, 512450, 768700),
            "hoh": _b(17700, 67450, 105700, 201750, 256200, 640600),
            "single": _b(12400, 50400, 105700, 201775, 256225, 640600),
            "mfs": _b(12400, 50400, 105700, 201775, 256225, 384350),
        }, RP2532 + " s.4.01, Tables 1-4"),
        std=Param({"single": D(16100), "mfs": D(16100), "mfj": D(32200),
                   "qss": D(32200), "hoh": D(24150)}, RP2532 + " s.4.14(1)"),
        dep_floor=Param(D(1350), RP2532 + " s.4.14(2)"),
        dep_addon=Param(D(450), RP2532 + " s.4.14(2)"),
        aged_blind=Param(D(1650), RP2532 + " s.4.14(3)"),
        aged_blind_unmarried=Param(D(2050), RP2532 + " s.4.14(3)"),
        cg=Param({"mfj": (D(98900), D(613700)), "qss": (D(98900), D(613700)),
                  "mfs": (D(49450), D(306850)), "hoh": (D(66200), D(579600)),
                  "single": (D(49450), D(545500))}, RP2532 + " s.4.03"),
        table_limit=Param(D(100000), "Form 1040 instructions, line 16 "
                          "(assumed unchanged until the 2026 instructions "
                          "are published)"),
    ),
    2027: dict(
        brackets=Param({
            "mfj": _b(25600, 104050, 218250, 416650, 529100, 793650),
            "hoh": _b(18250, 69650, 109100, 208300, 264550, 661350),
            "single": _b(12800, 52025, 109125, 208325, 264550, 661375),
            "mfs": _b(12800, 52025, 109125, 208325, 264550, 396825),
        }, RP2635 + " s.3.01, Tables 1-4"),
        std=Param({"single": D(16600), "mfs": D(16600), "mfj": D(33200),
                   "qss": D(33200), "hoh": D(24925)}, RP2635 + " s.3.15(1)"),
        dep_floor=Param(D(1400), RP2635 + " s.3.15(2)"),
        dep_addon=Param(D(500), RP2635 + " s.3.15(2)"),
        aged_blind=Param(D(1700), RP2635 + " s.3.15(3)"),
        aged_blind_unmarried=Param(D(2100), RP2635 + " s.3.15(3)"),
        cg=Param({"mfj": (D(102100), D(633600)), "qss": (D(102100), D(633600)),
                  "mfs": (D(51050), D(316800)), "hoh": (D(68350), D(598400)),
                  "single": (D(51050), D(563200))}, RP2635 + " s.3.03"),
        table_limit=Param(D(100000), "Form 1040 instructions, line 16 "
                          "(assumed unchanged until the 2027 instructions "
                          "are published)"),
    ),
}


# --- tax computations (the Tax Table and the QDCG worksheet) -------------
def schedule_tax(taxable, brackets):
    tax, lower = ZERO, ZERO
    for upper, rate in brackets:
        if taxable <= lower:
            break
        tax += (min(taxable, upper) - lower) * rate
        lower = upper
    return tax


def table_row(t):
    if t < 5:
        return ZERO, D(5)
    if t < 15:
        return D(5), D(15)
    if t < 25:
        return D(15), D(25)
    w = D(25) if t < 3000 else D(50)
    lo = (t // w) * w
    return lo, lo + w


def regular_tax(taxable, brackets, limit):
    taxable = D(taxable)
    if taxable <= 0:
        return ZERO
    if taxable < limit:                      # Tax Table: tax at row midpoint
        lo, hi = table_row(taxable)
        if hi == 5:
            return ZERO
        return whole_dollars(schedule_tax((lo + hi) / 2, brackets))
    return whole_dollars(schedule_tax(taxable, brackets))


def qdcg_tax(taxable, qualified, net_cg, brackets, cg, limit):
    """Qualified Dividends and Capital Gain Tax Worksheet, lines 1-25."""
    l1 = taxable
    l4 = min(l1, qualified + max(ZERO, net_cg))
    l5 = max(ZERO, l1 - l4)
    zero_max, fifteen_max = cg
    l7 = min(l1, zero_max)
    l8 = min(l5, l7)
    l9 = l7 - l8
    l10 = min(l1, l4)
    l12 = l10 - l9
    l14 = min(l1, fifteen_max)
    l16 = max(ZERO, l14 - (l5 + l9))
    l17 = min(l12, l16)
    l20 = l10 - (l9 + l17)
    l23 = l17 * D("0.15") + l20 * D("0.20") + regular_tax(l5, brackets, limit)
    return whole_dollars(min(l23, regular_tax(l1, brackets, limit)))


def _build(pk: RulePack, d: FactDictionary):
    F = "Form 1040 (%d)" % pk.year
    w = d.writable
    w("/filingStatus", "enum", choices=STATUSES, source=F + " filing status")
    w("/w2Box1Total", "dollar", source="Forms W-2, box 1, summed")
    w("/otherWages", "dollar", source=F + " lines 1b-1h")
    w("/taxableInterest", "dollar", source=F + " line 2b")
    w("/qualifiedDividends", "dollar", source=F + " line 3a")
    w("/ordinaryDividends", "dollar", source=F + " line 3b")
    w("/retirementIncome", "dollar", source=F + " lines 4b, 5b, 6b")
    w("/capitalGain", "dollar", source=F + " line 7a (Schedule D)")
    w("/qdcgNetGain", "dollar",
      source="QDCG worksheet line 3: smaller of Schedule D line 15 or 16")
    w("/schedule1Income", "dollar", source="Schedule 1 line 10")
    w("/adjustments", "dollar", source="Schedule 1 line 26")
    w("/canBeClaimedAsDependent", "bool", source=F + " line 12a")
    w("/spouseItemizesSeparately", "bool", source=F + " line 12b")
    w("/dualStatusAlien", "bool", source=F + " line 12c")
    w("/agedBlindBoxes", "int", source=F + " line 12d, boxes checked")
    w("/earnedIncome", "dollar",
      source="Standard deduction worksheet for dependents, line 1")
    w("/electsToItemize", "bool", source="Schedule A")
    w("/itemizedDeductions", "dollar", source="Schedule A line 17")
    w("/qbiDeduction", "dollar", source=F + " line 13a (Form 8995)")
    w("/schedule1A", "dollar", source=F + " line 13b (Schedule 1-A)")

    dv = d.derived
    dv("/line1a", "dollar", Round(Dep("/w2Box1Total")), F + " line 1a")
    dv("/line1z", "dollar", Add([Dep("/line1a"), Round(Dep("/otherWages"))]),
       F + " line 1z")
    dv("/line9", "dollar", Add([Dep("/line1z"), Round(Dep("/taxableInterest")),
                                Round(Dep("/ordinaryDividends")),
                                Round(Dep("/retirementIncome")),
                                Round(Dep("/capitalGain")),
                                Round(Dep("/schedule1Income"))]), F + " line 9")
    dv("/line11a", "dollar", Sub(Dep("/line9"), Round(Dep("/adjustments"))),
       F + " line 11a")
    # Standard deduction: a base and exceptions, in Catala's style.
    unmarried = Any_([Cmp(Dep("/filingStatus"), "==", Const("single")),
                      Cmp(Dep("/filingStatus"), "==", Const("hoh"))])
    per_box = If(unmarried, Const(pk.p("aged_blind_unmarried")),
                 Const(pk.p("aged_blind")))
    basic = Lookup(pk.p("std"), Dep("/filingStatus"), pk.src("std"))
    dependent_limit = Min([basic, Max([Const(pk.p("dep_floor")),
                                       Add([Dep("/earnedIncome"),
                                            Const(pk.p("dep_addon"))])])])
    base = Add([basic, Mul(Dep("/agedBlindBoxes"), per_box)])
    # 63(c)(5) is an exception to the base; 63(c)(6) is an exception to
    # both, so it wraps them. Equal-priority exceptions that both apply
    # raise ConflictError instead of picking one silently.
    with_dependent = Default(
        base=base,
        exceptions=[Exc(Dep("/canBeClaimedAsDependent"),
                        Add([dependent_limit,
                             Mul(Dep("/agedBlindBoxes"), per_box)]),
                        "IRC 63(c)(5)")])
    dv("/standardDeduction", "dollar", Default(
        base=with_dependent,
        exceptions=[Exc(Any_([All([Cmp(Dep("/filingStatus"), "==",
                                       Const("mfs")),
                                   Dep("/spouseItemizesSeparately")]),
                              Dep("/dualStatusAlien")]),
                        Const(D(0)), "IRC 63(c)(6)")]),
       "IRC 63(c); " + pk.src("std"))
    dv("/line12e", "dollar", If(Dep("/electsToItemize"),
                                Round(Dep("/itemizedDeductions")),
                                Dep("/standardDeduction")), F + " line 12e")
    dv("/line14", "dollar", Add([Dep("/line12e"), Round(Dep("/qbiDeduction")),
                                 Round(Dep("/schedule1A"))]), F + " line 14")
    dv("/line15", "dollar", Sub(Dep("/line11a"), Dep("/line14"), floor_zero=True),
       F + " line 15")
    br, cg, lim = pk.p("brackets"), pk.p("cg"), pk.p("table_limit")

    def tax(ti, status, qd, gain):
        b = br["mfj" if status == "qss" else status]
        if ti <= 0:
            return ZERO
        if qd > 0 or gain > 0:
            return qdcg_tax(ti, whole_dollars(qd), whole_dollars(gain), b,
                            cg[status], lim)
        return regular_tax(ti, b, lim)
    dv("/line16", "dollar", Call(tax, [Dep("/line15"), Dep("/filingStatus"),
                                       Dep("/qualifiedDividends"),
                                       Dep("/qdcgNetGain")], "tax"),
       F + " line 16; Tax Table or QDCG worksheet; " + pk.src("brackets"))


for _y, _params in YEARS.items():
    register(RulePack("us", _y, f"US federal Form 1040 lines 1a-16, {_y}",
                      date(_y, 1, 1), date(_y, 12, 31), _params, _build))
