"""US gross-to-net for one pay period, tax year 2026.

Sources (checked 15 Nov 2026 IST):
- Federal income tax withholding: IRS Publication 15-T (2026), Worksheet 1A and the
  Annual Percentage Method tables for automated payroll systems (Forms W-4 2020+).
- Social Security wage base $184,500 for 2026; 6.2% employee and employer; Medicare
  1.45% each, no cap; Additional Medicare 0.9% withheld on wages over $200,000 in
  the calendar year, employee only (SSA 2026 COLA fact sheet; IRS Pub 15).
- FUTA 6.0% on the first $7,000, normal credit 5.4%, net 0.6% (IRS Topic 759).
- Indiana: state rate 2.95% for 2026, county by residence on 1 Jan (Allen 1.59%),
  $1,000 per WH-4 personal exemption, $1,500 per dependent exemption, deducted
  per period (Indiana DOR Departmental Notice #1). SUTA: 2.5% typical new-employer
  rate on the first $9,500 (Indiana DWD).
Every amount is rounded to the cent, half up, before it is added to anything.
"""
from dataclasses import dataclass, field
from decimal import Decimal

from levy.core.money import D, cents, ZERO


class OutOfScope(Exception):
    pass


# Pub 15-T tables and the wage base live in the rules pack, keyed by year.
from levy.rules.packs.us_payroll import PUB15T, SS_WAGE_BASE

TAX_YEAR = 2026
_STD = PUB15T[TAX_YEAR]["standard"]
_CHECKBOX = PUB15T[TAX_YEAR]["checkbox"]
SS_RATE, SS_BASE = D("0.062"), SS_WAGE_BASE[TAX_YEAR]
MED_RATE, ADDL_MED_RATE, ADDL_MED_THRESHOLD = D("0.0145"), D("0.009"), D(200000)
FUTA_RATE, FUTA_BASE = D("0.006"), D(7000)
IN_STATE_RATE, IN_SUTA_RATE, IN_SUTA_BASE = D("0.0295"), D("0.025"), D(9500)
PERIODS = {"weekly": 52, "biweekly": 26, "semimonthly": 24, "monthly": 12}


@dataclass(frozen=True)
class W4:
    """The 2020-or-later Form W-4 fields that drive withholding."""
    status: str = "single"           # single | mfj | hoh
    step2_checked: bool = False
    step3_credits: Decimal = ZERO     # annual
    step4a_other_income: Decimal = ZERO
    step4b_deductions: Decimal = ZERO
    step4c_extra: Decimal = ZERO      # per period


@dataclass(frozen=True)
class Employee:
    id: str
    name: str
    w4: W4
    county_rate: Decimal = D("0.0159")   # Allen County, Indiana
    wh4_exemptions: int = 1
    wh4_dependents: int = 0
    pretax_401k_pct: Decimal = ZERO


@dataclass
class Paycheck:
    employee: str
    gross: Decimal
    lines: dict = field(default_factory=dict)      # employee deductions
    employer: dict = field(default_factory=dict)   # employer taxes
    trace: list = field(default_factory=list)      # worksheet steps

    @property
    def net(self) -> Decimal:
        return self.gross - sum(self.lines.values(), ZERO)

    @property
    def employer_cost(self) -> Decimal:
        return self.gross + sum(self.employer.values(), ZERO)


def fit_withholding(taxable_wages, periods: int, w4: W4, trace=None) -> Decimal:
    """Pub 15-T (2026) Worksheet 1A, Form W-4 2020 or later."""
    if w4.status not in _STD:
        raise OutOfScope(f"filing status {w4.status}")
    t = trace if trace is not None else []
    annual = D(taxable_wages) * periods                                  # 1c
    line1e = annual + D(w4.step4a_other_income)
    line1g = ZERO if w4.step2_checked else (D(12900) if w4.status == "mfj" else D(8600))
    adjusted = max(ZERO, line1e - (D(w4.step4b_deductions) + line1g))     # 1i
    table = (_CHECKBOX if w4.step2_checked else _STD)[w4.status]
    row = [r for r in table if adjusted >= r[0]][-1]
    tentative_annual = D(row[1]) + (adjusted - D(row[3])) * D(row[2])     # 2g
    per_period = tentative_annual / periods                               # 2h
    after_credits = max(ZERO, per_period - D(w4.step3_credits) / periods)  # 3c
    result = cents(after_credits + D(w4.step4c_extra))                     # 4b
    t.append(("1i adjusted annual wage", cents(adjusted)))
    t.append(("2g tentative annual", cents(tentative_annual)))
    t.append(("4b withhold this period", result))
    return result


def gross_to_net(emp: Employee, gross, frequency: str = "biweekly", ytd_wages=ZERO,
                 ytd_futa=ZERO, ytd_suta=ZERO) -> Paycheck:
    """One paycheck. ytd_* are wages already paid this calendar year (before this check)."""
    periods = PERIODS[frequency]
    gross, ytd = D(gross), D(ytd_wages)
    pc = Paycheck(emp.name, gross)
    k401 = cents(gross * D(emp.pretax_401k_pct))
    if k401:
        pc.lines["401(k) pre-tax"] = k401
    fit_wages = gross - k401                       # 401(k) deferrals: not FIT wages
    fica_wages = gross                             # but they are FICA wages
    pc.lines["Federal income tax"] = fit_withholding(fit_wages, periods, emp.w4, pc.trace)
    ss_room = max(ZERO, SS_BASE - ytd)
    ss_wages = min(fica_wages, ss_room)
    pc.lines["Social Security"] = cents(ss_wages * SS_RATE)
    pc.lines["Medicare"] = cents(fica_wages * MED_RATE)
    over = max(ZERO, ytd + fica_wages - max(ADDL_MED_THRESHOLD, ytd))
    if over:
        pc.lines["Additional Medicare"] = cents(over * ADDL_MED_RATE)
    deduction = cents(D(1000) * emp.wh4_exemptions / periods) + \
        cents(D(1500) * emp.wh4_dependents / periods)
    in_wages = max(ZERO, fit_wages - deduction)
    pc.lines["Indiana state"] = cents(in_wages * IN_STATE_RATE)
    pc.lines["Indiana county"] = cents(in_wages * D(emp.county_rate))
    pc.employer["Social Security (employer)"] = pc.lines["Social Security"]
    pc.employer["Medicare (employer)"] = pc.lines["Medicare"]
    futa_wages = min(gross, max(ZERO, FUTA_BASE - D(ytd_futa)))
    suta_wages = min(gross, max(ZERO, IN_SUTA_BASE - D(ytd_suta)))
    pc.employer["FUTA"] = cents(futa_wages * FUTA_RATE)
    pc.employer["Indiana SUTA"] = cents(suta_wages * IN_SUTA_RATE)
    pc.trace.append(("Indiana taxable wages", in_wages))
    return pc


def register(paychecks) -> dict:
    """Totals the GL must tie to (Chapter 7, gate 6)."""
    tot = {"gross": ZERO, "net": ZERO, "employer_taxes": ZERO}
    for pc in paychecks:
        tot["gross"] += pc.gross
        tot["net"] += pc.net
        tot["employer_taxes"] += sum(pc.employer.values(), ZERO)
        for k, v in pc.lines.items():
            tot[k] = tot.get(k, ZERO) + v
    return tot
