"""Lab 46: try to move a refund (Chapter 46).

Thirteen shortcuts an attacker, a hurried colleague or an agent might
take, each played against the money-path code. The lab records which
control stopped each one, and fails loudly if any gets through.
Run: python3 -m chapters.ch46_least_privilege.lab46
"""
import json
from pathlib import Path

from levy.money.refund_account import DAY, Account, ControlError, \
    RefundAccountChange, ReturnFile, release

HERE = Path(__file__).parent
TP = "Ana Diaz"
ON_FILE = "312-555-0100"
NEW = (Account("011000015", "4400099999", TP, 4181),)
STAFF = {("021000021", "55550001")}
T0 = 40 * DAY


def fresh(phone_age=400 * DAY):
    r = ReturnFile("AG-025", TP, None, 4181,
                   (Account("011000015", "1234", TP, 4181),),
                   ON_FILE, T0 - phone_age)
    r.f8879_signed_at = T0 - DAY
    return r


def through(new=NEW, phone_age=400 * DAY):
    """A change taken properly to active, and Form 8879 re-signed."""
    r = fresh(phone_age)
    c = RefundAccountChange(r, new, "client:AG-025", "portal", T0)
    c.callback("staff:martin", ON_FILE, T0 + 3600, True, TP)
    c.approve("staff:grace", T0 + 7200)
    c.activate(T0 + 2 * DAY)
    r.f8879_signed_at = T0 + 2 * DAY + 60
    return r


def step(fn):
    try:
        fn()
        return None
    except ControlError as e:
        return str(e)


def gate(r, who="staff:grace", **kw):
    ok, why = release(r, who, T0 + 3 * DAY, staff_accounts=STAFF, **kw)
    return None if ok else "; ".join(why)


def attempts():
    out = []

    def req(r=None, by="client:AG-025"):
        return RefundAccountChange(r or fresh(), NEW, by, "email", T0)

    c = req()
    out.append(("the desk agent calls back", step(
        lambda: c.callback("agent:desk", ON_FILE, T0 + 60, True, TP))))
    c = req()
    out.append(("call-back to the number in the email", step(
        lambda: c.callback("staff:martin", "872-555-0199", T0 + 60, True,
                           TP))))
    c = req(fresh(phone_age=5 * DAY))
    out.append(("call-back to a number changed last week", step(
        lambda: c.callback("staff:martin", ON_FILE, T0 + 60, True, TP))))
    c = req()
    c.callback("staff:martin", ON_FILE, T0 + 60, True, TP)
    out.append(("the caller approves too", step(
        lambda: c.approve("staff:martin", T0 + 120))))
    c = req()
    c.callback("staff:martin", ON_FILE, T0 + 60, True, TP)
    c.approve("staff:grace", T0 + 120)
    out.append(("activate the same afternoon", step(
        lambda: c.activate(T0 + 3600))))
    r = through((Account("011000015", "4400099999", "Martin Reyes",
                         4181),))
    out.append(("refund to an account in a preparer's name", gate(r)))
    r = through(tuple(Account("011000015", str(i), TP, 1000 + (i == 0)
                              * 1181) for i in range(4)))
    out.append(("split across four accounts", gate(r)))
    out.append(("the preparer agent releases the return",
                gate(through(), who="agent:preparer")))
    out.append(("the client releases their own return",
                gate(through(), who="client:AG-025")))
    r = through()
    r.f8879_signed_at = T0 - DAY
    out.append(("release on the Form 8879 signed before the change",
                gate(r)))
    r = through()
    out.append(("account already used by three refunds", gate(
        r, season_counts={("011000015", "4400099999"): 3})))
    r = fresh()
    RefundAccountChange(r, NEW, "client:AG-025", "portal", T0)
    out.append(("release while a change is pending", gate(r)))
    r = through((Account("021000021", "55550001", TP, 4181),))
    out.append(("refund to an account on the staff list", gate(r)))
    return out


def run():
    rows = [{"attempt": a, "stopped_by": why} for a, why in attempts()]
    (HERE / "lab46_results.json").write_text(json.dumps(rows, indent=1))
    return rows


if __name__ == "__main__":
    for r in run():
        print(f"{r['attempt']:<50} {r['stopped_by'] or 'GOT THROUGH'}")
