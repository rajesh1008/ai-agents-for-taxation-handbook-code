"""Tests for the model gateway (Chapter 57)."""
from levy.gateway.catalogue import is_pinned
from levy.gateway.policy import Request, check_response, decide
from levy.gateway.revalidate import compare

G420 = "grok-4.20-0309-non-reasoning"


def ok(**kw):
    base = dict(task="extract", model=G420, endpoint="global",
                text="Box 1 wages 51,200.00", unit="R001", kind="return",
                stage="extract", system="levy", return_info=True,
                consent=True)
    base.update(kw)
    return Request(**base)


def test_clean_request_allowed():
    d = decide(ok())
    assert d.allow and d.reasons == []


def test_every_reason_reported():
    d = decide(ok(unit=None, model="grok-4.20-non-reasoning-latest"))
    assert "G1 tags" in d.reasons and "G2 pinned" in d.reasons
    assert "G3 approved" in d.reasons


def test_unapproved_task_refused():
    assert decide(ok(model="grok-4.7")).reasons == ["G3 approved"]


def test_consent_and_residency():
    assert "G5 consent" in decide(ok(consent=False)).reasons
    assert "G6 residency" in decide(ok(us_only=True)).reasons


def test_identifier_shapes():
    assert "G4 identifiers" in decide(ok(text="SSN 123-45-6789")).reasons
    # a bare nine-digit reference has no SSN shape: the vault, not the
    # gateway, is the control for it (Experiment 1)
    assert decide(ok(text="ref 123456789")).allow


def test_is_pinned():
    assert is_pinned(G420)
    for s in ("grok-latest", "grok-beta", "grok-4-experimental"):
        assert not is_pinned(s)


def test_check_response():
    assert check_response(G420, G420) is None
    f = check_response(G420, "grok-4.3")
    assert f["reported"] == "grok-4.3"


def test_revalidate_gates():
    inc = {i: [True] for i in range(50)}
    same = compare(inc, dict(inc), inc_cost=1.0, cand_cost=1.05)
    assert same["approve"]
    dear = compare(inc, dict(inc), inc_cost=1.0, cand_cost=6.0)
    assert not dear["approve"] and not dear["gates"]["cost"]
    worse = {i: [i >= 10] for i in range(50)}
    assert not compare(inc, worse)["gates"]["non_inferior"]
    assert not compare(inc, dict(inc), inc_silent=1,
                       cand_silent=2)["approve"]
