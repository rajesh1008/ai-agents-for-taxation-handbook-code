"""Chapter 50: signals, runbook guards, clocks, evidence, pinned
results."""
import json
from datetime import datetime
from pathlib import Path

import pytest

from levy.incident.clocks import Incident, obligations
from levy.incident.evidence import EvidenceLog
from levy.incident.runbook import Case, GuardError
from levy.incident.signals import learn, check, page
from chapters.ch50_incident_response import simulate as sim, lab50

D = Path(lab50.__file__).parent
T0 = datetime(2028, 3, 3, 14, 50, tzinfo=sim.ET)


def load(n):
    return json.loads((D / n).read_text())


def keys(obs):
    return {f"{o.regime}|{o.audience}" for o in obs}


@pytest.mark.parametrize("on_host,minutes", [(False, 0.0), (True, 26.6)])
def test_page_fires_on_both_variants(on_host, minutes):
    b = learn(sim.baseline())
    ev = sim.test_week(on_host=on_host)
    pg = [p for p in page(check(ev, b)) if p["malicious"]]
    first = min(e["t"] for e in ev if e["malicious"])
    assert round((pg[0]["t"] - first).total_seconds() / 60, 1) == minutes


def test_no_honest_page():
    b = learn(sim.baseline())
    assert not [p for p in page(check(sim.test_week(), b))
                if not p["malicious"]]


def test_runbook_guards():
    c = Case()
    with pytest.raises(GuardError):
        c.move("triaged")
    c.severity = "high"
    c.move("triaged")
    with pytest.raises(GuardError):
        c.move("contained")
    c.credentials_revoked = True
    c.move("contained")
    with pytest.raises(GuardError):
        c.move("eradicated")
    c.scope_known = True
    c.move("eradicated")
    c.move("recovered")
    c.obligations = ["FTC", "IRS"]
    c.decisions = {"IRS": "sent"}
    with pytest.raises(GuardError):
        c.move("closed")
    c.decisions["FTC"] = "not required: 390 consumers"
    with pytest.raises(GuardError):
        c.move("closed")
    c.lessons_eval_ids = ["replay-2028-03-03"]
    c.move("closed")
    with pytest.raises(GuardError):
        Case(state="triaged").move("recovered")


def test_ftc_threshold_and_safe_harbor():
    i = Incident(T0, {"US-IN": 499})
    assert "FTC|Federal Trade Commission" not in keys(obligations(i))
    i = Incident(T0, {"US-IN": 500})
    assert "FTC|Federal Trade Commission" in keys(obligations(i))
    i = Incident(T0, {"US-IN": 900}, encrypted=True)
    assert not any(k.startswith(("FTC", "US-")) for k in
                   keys(obligations(i)))
    i = Incident(T0, {"US-IN": 900}, encrypted=True, key_compromised=True)
    assert "FTC|Federal Trade Commission" in keys(obligations(i))


def test_state_thresholds():
    k = keys(obligations(Incident(T0, {"US-TX": 249, "US-FL": 500,
                                       "US-CO": 500})))
    assert "US-TX|Attorney General" not in k
    assert "US-FL|Department of Legal Affairs" not in k
    assert "US-CO|Attorney General" in k
    k = keys(obligations(Incident(T0, {"US-TX": 250, "US-IN": 1001})))
    assert "US-TX|Attorney General" in k
    assert "US-IN|consumer reporting agencies" in k


def test_deadlines():
    obs = {f"{o.regime}|{o.audience}": o.deadline for o in obligations(
        Incident(T0, {"US-CA": 600, "EU": 3, "IND": 2}))}
    assert obs["CERT-In|CERT-In"] == datetime(2028, 3, 3, 20, 50,
                                              tzinfo=sim.ET)
    assert obs["GDPR|lead supervisory authority"].date().isoformat() == \
        "2028-03-06"
    assert obs["US-CA|affected residents"].date().isoformat() == \
        "2028-04-02"
    assert obs["US-CA|Attorney General"].date().isoformat() == \
        "2028-04-17"
    assert obs["IRS|IRS Stakeholder Liaison"] is None


def test_dpdp_start_date():
    early = Incident(datetime(2027, 5, 12, 9, tzinfo=sim.ET), {"IND": 5})
    late = Incident(datetime(2027, 5, 13, 9, tzinfo=sim.ET), {"IND": 5})
    assert not any(k.startswith("DPDP") for k in keys(obligations(early)))
    assert "DPDP|Data Protection Board (detailed)" in \
        keys(obligations(late))


def test_evidence_chain():
    log = EvidenceLog()
    for k in range(4):
        log.append(f"t{k}", "a", "x", {"k": k})
    anchor = log.head
    assert log.verify(anchor) is None
    log.records[2]["detail"]["k"] = 9
    assert log.verify(anchor) == 2


def test_pinned_results():
    d = load("detect_results.json")
    assert d["off_host"]["fetches_before_page"] == 1
    assert d["on_host"]["fetches_before_page"] == 65
    s = load("scope_results.json")
    assert [s[k]["notices"] for k in ("L0", "L1", "L2", "L3")] == \
        [18, 16, 15, 15]
    assert [s[k]["ftc_count"] for k in ("L1", "L2")] == [1118, 390]
    e = load("evidence_results.json")
    assert e["rebuilt_without_anchor"] is None
    assert e["rebuilt_with_anchor"] == 6
    lab = load("lab50_results.json")
    assert lab["off_host"]["bind_registered_on_arrival"] == \
        {"attack_served": 0, "honest_refused": 0}
    assert lab["off_host"]["bind_forgot_new_host"]["honest_refused"] == 769
    assert lab["on_host"]["cap_1.5x"]["attack_served"] == 144
    c = load("clocks_results.json")
    assert len(c["rows"]) == 16
    best = [r for r in c["rows"] if r["model"] == "grok-4.3"
            and r["prompt"] == "v2"]
    assert sum(not (r["missing"] or r["extra"] or r["wrong"])
               for r in best) == 1
