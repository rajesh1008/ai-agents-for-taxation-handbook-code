"""Casa Reyes Taqueria LLC, second quarter 2027: register, draft Form 941, deposits, GL.

Synthetic facts. The LLC elected S status effective 1 May 2027 (Chapter 29) and keeps
its EIN; Tomás Reyes is on payroll from the pay period starting 9 May at $58,000 a year.
Biweekly pay on Fridays; each period ends the Saturday six days before the pay date.
Servers are paid a cash wage plus tips reported to the employer. Federal income tax
withheld is as the payroll provider computed it; Levy takes it as given and ties the
return to the register, the deposits and the ledger. Monthly schedule depositor.

Run from code/:  python -m chapters.ch31_payroll_agents.casa_reyes_q2
"""
from datetime import date, timedelta
from decimal import Decimal

from levy.core.money import D, ZERO, cents
from levy.payroll.filings import PayLine, form941, tie_out, deposit_check
from levy.calendar.penalties import failure_to_deposit

YEAR, QUARTER = 2027, 2
PAY_DATES = [date(2027, 4, 2), date(2027, 4, 16), date(2027, 4, 30), date(2027, 5, 14),
             date(2027, 5, 28), date(2027, 6, 11), date(2027, 6, 25)]
#  id, name, hourly rate or salary, base hours, tipped, first pay date, last pay date
STAFF = [
    ("E1", "Carmen Ruiz", "20.00", 80, False, None, None),
    ("E2", "Diego Flores", "17.00", 76, False, None, None),
    ("E3", "Sofia Martinez", "5.00", 60, True, None, None),
    ("E4", "Kevin Nguyen", "5.00", 56, True, None, None),
    ("E5", "Isabel Cruz", "5.00", 50, True, None, None),
    ("E6", "Marcus Hill", "15.00", 64, False, None, None),
    ("E7", "Lily Chen", "14.00", 40, False, None, date(2027, 6, 11)),   # left 5 June
    ("E8", "Ruben Ortiz", "17.50", 72, False, None, None),
    ("E9", "Tomás Reyes (officer)", "58000", None, False, date(2027, 5, 28), None),
]
FIT_RATE = {"E1": "0.071", "E2": "0.058", "E3": "0.064", "E4": "0.049", "E5": "0.052",
            "E6": "0.041", "E7": "0.022", "E8": "0.060", "E9": "0.083"}  # provider's results


def period(pd):
    end = pd - timedelta(days=6)
    return end - timedelta(days=13), end


def register():
    rows = []
    for i, pd in enumerate(PAY_DATES):
        start, end = period(pd)
        for eid, name, rate, hours, tipped, first, last in STAFF:
            if (first and pd < first) or (last and pd > last):
                continue
            if hours is None:
                wages = cents(D(rate) / 26)
            else:
                h = hours + (i * 3 + int(eid[1:]) * 2) % 7 - 3
                wages = cents(D(rate) * h)
            tips = D((900 + (i * 137 + int(eid[1:]) * 211) % 420)) if tipped else ZERO
            pay = wages + tips
            rows.append(PayLine(name, pd, start, end, wages, tips,
                                cents(pay * D(FIT_RATE[eid])), cents(pay * D("0.062")),
                                cents(pay * D("0.0145"))))
    return rows


def engine():
    return form941(register(), YEAR, QUARTER, ytd_before={}, deposits=sum(
        (D(a) for _, a, _ in DEPOSITS), ZERO))


def engine_months():
    return form941(register(), YEAR, QUARTER, ytd_before={})["16 months"]


def _deposits():
    """EFTPS history: (date, amount, liability month). Tomás made the May deposit himself."""
    m = engine_months()
    return [(date(2027, 5, 13), m[0], 4), (date(2027, 6, 17), m[1], 5),
            (date(2027, 7, 14), m[2], 6)]


DEPOSITS = _deposits()


def draft_941():
    """The provider's draft: correct except line 1, which counts Lily Chen."""
    d = dict(engine())
    d["1"] = 9
    return d


def ledger():
    """GL wage accounts for the quarter. Tomás's 28 May line was mapped to 3200 Owner draws."""
    reg = register()
    gross = sum((p.wages + p.tips for p in reg), ZERO)
    t1 = next(p for p in reg if p.employee.startswith("Tomás") and
              p.pay_date == date(2027, 5, 28))
    officer = [p for p in reg if p.employee.startswith("Tomás")]
    staff = gross - sum((p.wages + p.tips for p in officer), ZERO)
    return {"6100 Wages and tips": staff,
            "6110 Officer compensation": sum((p.wages for p in officer), ZERO) - t1.wages,
            "3200 Owner draws (from payroll journal)": t1.wages}


def findings():
    eng = engine()
    out = {"tie_out": tie_out(draft_941(), eng)}
    rows = deposit_check(dict(zip((4, 5, 6), eng["16 months"])), DEPOSITS, YEAR)
    out["deposits"] = rows
    out["ftd_penalty_may"] = failure_to_deposit(rows[1]["owed"], rows[1]["days_late"])
    gl = ledger()
    reg_gross = eng["2"]
    gl_wages = gl["6100 Wages and tips"] + gl["6110 Officer compensation"]
    out["gl_vs_register"] = reg_gross - gl_wages
    return out


def run(verbose=True):
    eng, f = engine(), findings()
    if verbose:
        for k in ("1", "2", "3", "5a", "5b", "5c", "5e", "6", "7", "10", "12", "13",
                  "14", "15", "16 months", "16 residue", "due"):
            print(f"{k:10s} {eng[k]}")
        print("tie-out:", f["tie_out"])
        for r in f["deposits"]:
            print("deposit", r)
        print("FTD penalty (May):", f["ftd_penalty_may"])
        print("register gross minus GL wages:", f["gl_vs_register"])
        print("employees on 12 June:", eng["1"], "| rows:", len(register()))
    return eng, f


if __name__ == "__main__":
    run()
