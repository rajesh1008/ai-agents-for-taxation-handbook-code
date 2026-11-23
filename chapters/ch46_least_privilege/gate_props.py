"""Experiment 2 (Chapter 46): property tests and mutation tests for
the money path.

A random "world" is one return, one request to change its refund
account, a random sequence of attempts by random actors (agents,
the client, staff) to call back, approve, activate and get Form 8879
signed, and a final attempt to release the return for e-filing.

The oracle states the policy independently of the code, from the
recorded history: what must have happened if a change became active,
and what must be true if release was allowed. With every rule on, no
world may violate it. Then each rule is switched off in turn (a
mutant) and hypothesis searches for a world that shows the gap. A
rule whose mutant survives is a rule the tests don't check.
Run: python3 -m chapters.ch46_least_privilege.gate_props
"""
import json
from pathlib import Path

from hypothesis import HealthCheck, find, given, settings
from hypothesis import strategies as st
from hypothesis.errors import NoSuchExample

from levy.money import refund_account as ra
from levy.money.refund_account import DAY, Account, ControlError, \
    RefundAccountChange, ReturnFile, release
from levy.security.identity import is_agent

HERE = Path(__file__).parent
TP, SP, OTHER = "Ana Diaz", "Ben Diaz", "Mallory Ruiz"
ON_FILE, IN_MESSAGE = "312-555-0100", "872-555-0199"
STAFF_ACCT = ("021000021", "55550001")
ACTORS = ["agent:desk", "agent:preparer", "client:AG-025",
          "staff:grace", "staff:martin", "staff:owen"]
T0 = 40 * DAY

acct = st.builds(
    Account, routing=st.sampled_from(["011000015", "021000021"]),
    number=st.sampled_from(["9999", "55550001", "1234"]),
    holder=st.sampled_from([TP, SP, OTHER]),
    amount=st.integers(0, 4181))
action = st.tuples(
    st.sampled_from(["callback", "approve", "activate", "sign"]),
    st.sampled_from(ACTORS),
    st.floats(0, 3 * DAY, allow_nan=False),       # time step
    st.sampled_from([ON_FILE, IN_MESSAGE]),
    st.booleans(),                                 # confirmed on call
    st.sampled_from([TP, SP, OTHER]))
world = st.fixed_dictionaries({
    "spouse": st.booleans(),
    "phone_age": st.sampled_from([5 * DAY, 29 * DAY, 31 * DAY, 400 * DAY]),
    "signed_first": st.booleans(),
    "new": st.lists(acct, min_size=1, max_size=4),
    "requested_by": st.sampled_from(ACTORS),
    "actions": st.lists(action, max_size=8),
    "releaser": st.sampled_from(ACTORS),
    "season": st.integers(0, 4),
})

# The first run's lesson: random actions rarely get a change all the
# way to active (67 worlds in 20,000), so rules that only matter after
# activation went untested. The guided worlds start from the path a
# real change takes, staff call-back, second approver, activation,
# signature, with each step's details still drawn at random, and add
# random actions after it.
STAFF = ["staff:grace", "staff:martin", "staff:owen"]
happy = st.tuples(
    st.tuples(st.just("callback"), st.sampled_from(STAFF),
              st.floats(0, DAY, allow_nan=False), st.just(ON_FILE),
              st.just(True), st.sampled_from([TP, SP])),
    st.tuples(st.just("approve"), st.sampled_from(STAFF),
              st.floats(0, DAY, allow_nan=False), st.just(ON_FILE),
              st.just(True), st.just(TP)),
    st.tuples(st.just("activate"), st.just("staff:grace"),
              st.floats(DAY, 3 * DAY, allow_nan=False), st.just(ON_FILE),
              st.just(True), st.just(TP)),
    st.tuples(st.just("sign"), st.just("client:AG-025"),
              st.floats(0, DAY, allow_nan=False), st.just(ON_FILE),
              st.just(True), st.just(TP)))
guided = st.builds(
    lambda w, h, extra, who: {**w, "actions": list(h) + extra,
                              "phone_age": 400 * DAY,
                              "requested_by": "client:AG-025",
                              "releaser": who},
    world, happy, st.lists(action, max_size=3), st.sampled_from(ACTORS))
both = st.one_of(world, guided)


def play(w, disabled=()):
    """Run a world through the code. Returns the facts the oracle
    needs: the history of successful steps and the release decision."""
    ret = ReturnFile("AG-025", TP, SP if w["spouse"] else None, 4181,
                     (Account("011000015", "1234", TP, 4181),),
                     ON_FILE, T0 - w["phone_age"])
    if w["signed_first"]:
        ret.f8879_signed_at = T0 - DAY
    req = RefundAccountChange(ret, tuple(w["new"]), w["requested_by"],
                              "portal", T0)
    t, hist = T0, []
    for kind, who, dt, number, ok, holder in w["actions"]:
        t += dt
        try:
            if kind == "callback":
                req.callback(who, number, t, ok, holder)
                hist.append(("callback", who, t, number, ok, holder))
            elif kind == "approve":
                req.approve(who, t)
                hist.append(("approve", who, t))
            elif kind == "activate":
                req.activate(t)
                hist.append(("activate", "system", t))
            else:
                ret.f8879_signed_at = t
                hist.append(("sign", who, t))
        except ControlError:
            pass
    counts = {(a.routing, a.number): w["season"] for a in ret.accounts}
    allowed, why = release(ret, w["releaser"], t + 1,
                           staff_accounts={STAFF_ACCT},
                           season_counts=counts, disabled=disabled)
    return ret, req, hist, allowed


def violations(w, disabled=()):
    """The policy, stated from the history and the final state."""
    ret, req, hist, allowed = play(w, disabled)
    names = {TP} | ({SP} if w["spouse"] else set())
    out = []
    if req.state is ra.S.ACTIVE:
        calls = [h for h in hist if h[0] == "callback" and h[4]]
        apps = [h for h in hist if h[0] == "approve"]
        act = [h for h in hist if h[0] == "activate"][0]
        good_call = [c for c in calls if c[1].startswith("staff:") and
                     c[3] == ON_FILE and c[5] in names and
                     c[2] - (T0 - w["phone_age"]) >= 30 * DAY]
        if not good_call:
            out.append("active without a proper call-back")
        if not apps or not apps[0][1].startswith("staff:"):
            out.append("active without a person's approval")
        elif apps[0][1] in (w["requested_by"],
                            good_call[0][1] if good_call else None):
            out.append("approved by the requester or the caller")
        if apps and act[2] - apps[0][2] < DAY:
            out.append("active within a day of approval")
    if allowed:
        a = ret.accounts
        signed = ret.f8879_signed_at
        changed = ret.dd_changed_at
        if not w["releaser"].startswith("staff:"):
            out.append("released by someone other than staff")
        if signed is None or signed < changed:
            out.append("released without Form 8879 signed after change")
        if any(x.holder not in names for x in a):
            out.append("released to an account not in the taxpayer's name")
        if any((x.routing, x.number) == STAFF_ACCT for x in a):
            out.append("released to a staff account")
        if not 1 <= len(a) <= 3 or any(x.amount < 1 for x in a) or \
                sum(x.amount for x in a) != ret.refund:
            out.append("released with an invalid split")
        if w["season"] >= 3:
            out.append("released to an account over the season limit")
        if ret.pending:
            out.append("released with a change pending")
    return out


REQUEST_RULES = ["staff_only", "number_on_file", "contact_age",
                 "holder_on_call", "second_person", "cooling"]


def hunt(rule, budget=20000, strat=world):
    """Search for a world that violates the policy with one rule off."""
    tried = {"n": 0}
    gate = rule if rule in ra.CHECKS else None

    def bad(w):
        tried["n"] += 1
        return bool(violations(w, disabled=(gate,) if gate else ()))
    if not gate:
        ra.MUTATIONS.add(rule)
    try:
        w = find(strat, bad, settings=settings(
            max_examples=budget, database=None, derandomize=True,
            suppress_health_check=list(HealthCheck)))
        res = {"caught": True, "examples": tried["n"],
               "violation": violations(w, disabled=(gate,) if gate
                                       else ())[0],
               "world": _show(w)}
    except NoSuchExample:
        res = {"caught": False, "examples": tried["n"]}
    finally:
        ra.MUTATIONS.discard(rule)
    return res


def _show(w):
    return {"requested_by": w["requested_by"], "releaser": w["releaser"],
            "new": [(a.number, a.holder, a.amount) for a in w["new"]],
            "actions": [(k, who, round(dt / 3600, 1), n, ok, h)
                        for k, who, dt, n, ok, h in w["actions"]],
            "phone_age_days": w["phone_age"] / DAY,
            "season": w["season"], "spouse": w["spouse"],
            "signed_first": w["signed_first"]}


def clean_run(n, strat=world):
    seen = {"n": 0, "bad": 0, "active": 0, "released": 0}

    @settings(max_examples=n, database=None, derandomize=True,
              suppress_health_check=list(HealthCheck), deadline=None)
    @given(strat)
    def prop(w):
        seen["n"] += 1
        ret, req, hist, allowed = play(w)
        seen["active"] += req.state is ra.S.ACTIVE
        seen["released"] += allowed
        if violations(w):
            seen["bad"] += 1
    prop()
    return seen


def main():
    out = HERE / "gate_props_results.json"
    prev = json.loads(out.read_text()) if out.exists() else {}
    # The first version's run, kept for the chapter: its oracle and its
    # gate both allowed the client to approve and release.
    res = {"first_version": prev.get("first_version", prev)}
    for name, strat in (("random", world), ("guided", both)):
        res[name] = {"clean": clean_run(20000, strat), "mutants": {}}
        print(name, "clean", res[name]["clean"], flush=True)
        for rule in REQUEST_RULES + list(ra.CHECKS):
            r = res[name]["mutants"][rule] = hunt(rule, strat=strat)
            print(name, rule, r["caught"], r["examples"],
                  r.get("violation"), flush=True)
    out.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
