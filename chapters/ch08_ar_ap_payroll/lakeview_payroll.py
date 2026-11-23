"""Lab 8, part 1: Lakeview's 14 August 2026 payroll, gross to net, and the register
that the general ledger must tie to.

Run from code/:  python -m chapters.ch08_ar_ap_payroll.lakeview_payroll
"""
from levy.core.money import ZERO
from levy.payroll.us import gross_to_net, register
from chapters.ch08_ar_ap_payroll.staff import employees, PERIOD


def run(verbose=True):
    checks = []
    for e, gross in employees():
        ytd = gross * PERIOD                 # same pay every period, for the lab
        pc = gross_to_net(e, gross, "biweekly", ytd_wages=ytd, ytd_futa=ytd, ytd_suta=ytd)
        checks.append(pc)
    if verbose:
        m = checks[0]
        print(f"Worked example: {m.employee}, gross {m.gross}")
        for k, v in m.lines.items():
            print(f"  {k:<22} {v:>9}")
        print(f"  {'Net pay':<22} {m.net:>9}")
        for k, v in m.trace:
            print(f"    trace: {k:<26} {v}")
        print("Employer taxes:", {k: str(v) for k, v in m.employer.items()})
        print("\nRegister, 14 Aug 2026 (11 employees)")
        for k, v in register(checks).items():
            print(f"  {k:<22} {v:>10}")
    return checks


if __name__ == "__main__":
    run()
