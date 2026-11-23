"""Failure injection for the 941 tie-out (Lab 31). No model call.

Seeds one fault at a time into the provider's draft, the deposits, the ledger or the
register, reruns the checks, and reports which ones fired. The last fault, a tip report
that never reached the register, changes the register and the return together, so no
tie-out can see it.

Run from code/:  python -m chapters.ch31_payroll_agents.inject
"""
from dataclasses import replace
from datetime import date

from levy.core.money import D, ZERO
from levy.payroll.filings import form941, tie_out, deposit_check
from . import casa_reyes_q2 as C


def checks(draft, deposits, ledger, register):
    eng = form941(register, C.YEAR, C.QUARTER, ytd_before={},
                  deposits=sum((D(a) for _, a, _ in deposits), ZERO))
    fired = []
    if [x for x in tie_out(draft, eng) if not x.startswith("line 1:")]:
        fired.append("return vs register")
    rows = deposit_check(dict(zip((4, 5, 6), eng["16 months"])), deposits, C.YEAR)
    if any(r["days_late"] for r in rows if r["month"] != 5) or any(r["short"] for r in rows):
        fired.append("deposits")
    gl = ledger["6100 Wages and tips"] + ledger["6110 Officer compensation"]
    if gl != eng["2"] - C.ledger()["3200 Owner draws (from payroll journal)"]:
        fired.append("ledger vs register")
    return fired


def baseline():
    return dict(C.draft_941()), list(C.DEPOSITS), dict(C.ledger()), list(C.register())


def faults():
    out = []
    d, dep, gl, reg = baseline()
    d2 = dict(d); d2["5b"] = d["5b"] - D(1846)
    out.append(("June tips left off line 5b", (d2, dep, gl, reg)))
    d2 = dict(d); m = list(d["16 months"]); m[1] += D(100); m[2] -= D(100)
    d2["16 months"] = m
    out.append(("$100 moved from June to May on line 16", (d2, dep, gl, reg)))
    d2 = dict(d); d2["3"] = d["3"] + D("0.10")
    out.append(("Line 3 off by ten cents", (d2, dep, gl, reg)))
    dep2 = list(dep); dep2[2] = (dep[2][0], dep[2][1] - D(500), 6)
    out.append(("June deposit $500 short", (d, dep2, gl, reg)))
    dep2 = list(dep); dep2[0] = (date(2027, 5, 19), dep[0][1], 4)
    out.append(("April deposit two days late", (d, dep2, gl, reg)))
    gl2 = dict(gl); gl2["6100 Wages and tips"] -= D(1846)
    out.append(("Tips not posted to the ledger", (d, dep, gl2, reg)))
    last = [p for p in reg if p.pay_date == date(2027, 6, 25) and p.tips][0]
    reg2 = [replace(p, tips=p.tips - D(400)) if p is last else p for p in reg]
    eng2 = form941(reg2, C.YEAR, C.QUARTER, ytd_before={},
                   deposits=sum((D(a) for _, a, _ in dep), ZERO))
    d2 = dict(eng2); d2["1"] = 9
    gl2 = dict(gl); gl2["6100 Wages and tips"] -= D(400)
    out.append(("A $400 tip report never entered in payroll", (d2, dep, gl2, reg2)))
    return out


def run(verbose=True):
    base = checks(*baseline())
    rows = []
    for name, args in faults():
        fired = [x for x in checks(*args) if x not in base]
        rows.append({"fault": name, "fired": fired})
        if verbose:
            print(f"{name:45s} {', '.join(fired) or 'None'}")
    return {"baseline": base, "rows": rows}


if __name__ == "__main__":
    run()
