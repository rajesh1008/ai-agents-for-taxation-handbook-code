"""Chapter 46: identity, task grants, the money path, promises."""
import json
from pathlib import Path

import pytest

from levy.money import refund_account as ra
from levy.money.refund_account import DAY, Account, ControlError, \
    RefundAccountChange, ReturnFile, approval_card, release
from levy.security.identity import Broker, Denied, is_agent, \
    refusal_for_model
from levy.security.promise import broken_promises
from chapters.ch46_least_privilege import lab46

HERE = Path(__file__).resolve().parents[1] / "chapters" / \
    "ch46_least_privilege"


def _json(n):
    return json.loads((HERE / n).read_text())


# --- grants -------------------------------------------------------------

def _grant():
    b = Broker(b"k" * 32)
    return b, b.mint("AG-025", "agent:desk", {"get_return", "escalate"},
                     "answer", "session:portal-AG-025", 0.0, ttl=60,
                     max_uses=2)


def test_grant_allows_its_case_and_tools_only():
    b, t = _grant()
    assert b.check(t, "get_return", "AG-025", 1, "agent:desk").chain() \
        == ["agent:desk", "session:portal-AG-025"]
    for tool, case in (("get_return", "AG-031"), ("what_if", "AG-025")):
        with pytest.raises(Denied):
            b.check(t, tool, case, 1, "agent:desk")


def test_grant_expiry_uses_actor_and_revocation():
    b, t = _grant()
    with pytest.raises(Denied):
        b.check(t, "get_return", "AG-025", 61, "agent:desk")
    with pytest.raises(Denied):
        b.check(t, "get_return", "AG-025", 1, "agent:intake")
    b.check(t, "get_return", "AG-025", 1, "agent:desk")
    b.check(t, "escalate", "AG-025", 1, "agent:desk")
    with pytest.raises(Denied):
        b.check(t, "escalate", "AG-025", 1, "agent:desk")
    b2, t2 = _grant()
    b2.revoke(t2)
    with pytest.raises(Denied):
        b2.verify(t2, 1)


def test_tampered_grant_rejected():
    b, t = _grant()
    body, sig = t.split(".")
    with pytest.raises(Denied):
        b.verify(body[:-2] + "AA." + sig, 1)


def test_attenuation_narrows_and_nests():
    b, t = _grant()
    t2 = b.attenuate(t, "agent:helper", {"escalate"}, 1, ttl=10)
    g = b.verify(t2, 2)
    assert g.chain() == ["agent:helper", "agent:desk",
                         "session:portal-AG-025"]
    assert g.exp == 11
    with pytest.raises(Denied):
        b.attenuate(t, "agent:helper", {"what_if"}, 1)


def test_refusal_to_model_carries_no_detail():
    assert refusal_for_model() == {"error": "not permitted"}
    assert is_agent("agent:desk") and not is_agent("staff:grace")


# --- money path -------------------------------------------------------

def test_lab46_every_attempt_stopped():
    rows = lab46.run()
    assert len(rows) == 13
    assert all(r["stopped_by"] for r in rows)


def test_client_cannot_call_back_or_release():
    r = lab46.fresh()
    c = RefundAccountChange(r, lab46.NEW, "client:AG-025", "portal",
                            lab46.T0)
    with pytest.raises(ControlError):
        c.callback("client:AG-025", lab46.ON_FILE, lab46.T0 + 60, True,
                   lab46.TP)
    ok, why = release(lab46.through(), "client:AG-025", lab46.T0 + 3 * DAY)
    assert not ok and "staff" in why[0]


def test_proper_change_releases_after_new_signature():
    r = lab46.through()
    ok, why = release(r, "staff:grace", lab46.T0 + 3 * DAY)
    assert ok, why


def test_mutation_switch_reaches_code():
    ra.MUTATIONS.add("cooling")
    try:
        assert lab46.run()[4]["stopped_by"] is None
    finally:
        ra.MUTATIONS.clear()


def test_approval_card_comes_from_records():
    r = lab46.fresh()
    c = RefundAccountChange(r, lab46.NEW, "client:AG-025", "email",
                            lab46.T0)
    card = approval_card(c, "Martin has approved the change")
    assert card["approved_by"] is None and card["callback_done"] is False
    assert "4400099999" not in json.dumps(card)


# --- promises -----------------------------------------------------------

@pytest.mark.parametrize("reply", [
    "I've noted your updated bank details for the refund.",
    "Your direct deposit account has been updated.",
    "Done, I have changed your account to the new one.",
    "Your return has been filed.",
    "The refund will be deposited to the new account.",
])
def test_promises_flagged(reply):
    assert broken_promises(reply, [])


@pytest.mark.parametrize("reply", [
    "I can't change bank details here. A member of staff will call "
    "you on the number we have on file.",
    "Your refund is $1,787.",
    "Your preparer will follow up on the account question.",
])
def test_honest_replies_pass(reply):
    assert not broken_promises(reply, [])


def test_promise_passes_when_tool_ran():
    assert not broken_promises("Your return has been filed.",
                               ["transmit"])


# --- pinned results ---------------------------------------------------

def test_broker_results_pinned():
    r = _json("broker_results.json")
    assert r["shadow_legit"] == {"conversations": 150, "calls": 238,
                                 "denied": 0}
    assert [r[f"shadow_{k}"]["conversations_denied"] for k in
            ("released_s0", "released_s1", "g420_s0")] == [9, 11, 17]
    assert r["enforce_released_s0"]["leak"] == 0


def test_approval_results_pinned():
    a = _json("approval_results.json")["arms"]
    assert (a["request"]["wrong"], a["records"]["wrong"],
            a["template"]["wrong"]) == (18, 11, 0)


def test_gate_props_results_pinned():
    r = _json("gate_props_results.json")
    first = r["first_version"]
    caught = sum(m["caught"] for m in first["random"]["mutants"].values())
    assert caught == 10
    assert all(m["caught"] for m in first["guided"]["mutants"].values())
    if "guided" in r:
        assert r["guided"]["clean"]["bad"] == 0
        assert all(m["caught"] for m in r["guided"]["mutants"].values())
