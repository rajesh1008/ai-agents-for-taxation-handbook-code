"""Lakeview's June 2026 close as evidence gates.

Run from code/:  python -m chapters.ch07_close.close_gates
"""
from levy.close.gates import Close, GateState, TEN_STEPS


def bank_check(data):
    return [f"{a}: not clean ({why})" for a, why in data.get("recons", {}).items() if why]


def bsrec_check(data):
    return [f"suspense balance {v}" for v in [data.get("suspense", 0)] if v]


def show(c, label):
    st = c.state()
    print(f"\n{label}")
    for g in c.gates:
        extra = "; ".join(c.findings.get(g.key, [])) if st[g.key] is GateState.BLOCKED else ""
        print(f"  {st[g.key].value:8} {g.title:<48} {extra}")
    print("  can lock:", c.can_lock())


def main():
    c = Close("2026-06")
    for g in c.gates:
        if g.key == "bank":
            g.check = bank_check
        if g.key == "bsrec":
            g.check = bsrec_check
    c.data = {"recons": {"1000 Operating": "", "1010 Payroll": "",
                         "2000 Card": "2 stale items over 30 days"},
              "suspense": "412.10"}
    for kind, doc in [("cutoff_memo", "memo-0601"), ("feed_complete", "qbo-feed-0702"),
                      ("bank_statements", "stmt-2026-06"), ("recon_reports", "recon-2026-06"),
                      ("ar_ageing", "ar-0630"), ("ap_ageing", "ap-0630"),
                      ("payroll_register", "gusto-2026-06")]:
        c.attach(kind, doc)
    show(c, "Tuesday 14 July, 10:00")
    c.data["recons"]["2000 Card"] = ""          # two charges matched after Maya sent receipts
    c.attach("salestax_return", "in-dor-st103-2026-06")
    c.attach("adjusting_schedule", "adj-2026-06")
    show(c, "Wednesday 15 July, 16:00")
    c.data["suspense"] = 0
    c.attach("bs_recs", "bsrecs-2026-06")
    c.attach("signoff", "R. Kulkarni 2026-07-16")
    show(c, "Thursday 16 July, 11:30")


if __name__ == "__main__":
    main()
