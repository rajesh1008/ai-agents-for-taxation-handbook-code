from datetime import date, datetime

from levy.privacy.breach import clocks
from levy.privacy.erasure import Holding, decide
from levy.privacy.regimes import Flow, applicable, exempt
from levy.privacy.transfers import Transfer, gaps


def names(f):
    return {(r.name, r.role) for r in applicable(f)}


def test_indiana_client_in_us():
    f = Flow("client", "US-IN", "ashgrove", "US", "US", "return")
    assert {n for n, _ in names(f)} == {"FTC Safeguards", "IRC 7216",
                                        "Indiana breach"}
    assert exempt(f)[0].name == "Indiana CDPA"


def test_pune_processing_of_us_client_is_s17():
    f = Flow("client", "US-IN", "ashgrove", "US", "IN", "return")
    roles = dict(names(f))
    assert roles["DPDP"].startswith("s.17(1)(d)")
    assert "CERT-In" in roles


def test_india_resident_client_gets_full_dpdp():
    f = Flow("client", "IN", "ashgrove", "US", "US", "return")
    assert ("DPDP", "fiduciary") in names(f)


def test_eu_resident_client_gdpr_controller():
    f = Flow("client", "DE", "ashgrove", "US", "US", "return")
    assert ("GDPR", "controller") in names(f)
    assert "Indiana breach" not in {n for n, _ in names(f)}


def test_ccpa_needs_revenue():
    f = Flow("client", "US-CA", "ashgrove", "US", "US", "return")
    assert "CCPA" not in {n for n, _ in names(f)}
    assert "CCPA" in {r.name for r in applicable(f, 30_000_000)}


def test_breach_ftc_threshold_and_cert_in():
    aware = datetime(2028, 3, 2, 10, 40)
    f = Flow("client", "US-IN", "ashgrove", "US", "IN", "return")
    small = clocks({f: 499}, aware)
    assert "FTC Safeguards" not in {c.regime for c in small}
    big = clocks({f: 500}, aware)
    assert "FTC Safeguards" in {c.regime for c in big}
    first = min((c for c in big if c.due), key=lambda c: c.due)
    assert first.regime == "CERT-In"
    assert (first.due - aware).total_seconds() == 6 * 3600


def test_dpdp_processor_notifies_fiduciary():
    f = Flow("client_employee", "IN", "nb", "IN", "IN", "payroll")
    cs = clocks({f: 10}, datetime(2028, 3, 2))
    assert any(c.recipient == "fiduciary (client)" for c in cs)


def test_erasure_gdpr_uses_legal_claims():
    hs = [Holding("documents", date(2030, 4, 15), "assessment period"),
          Holding("model_cache", date(2030, 4, 15), "")]
    ds = decide(hs, True, date(2028, 3, 20))
    assert ds[0].action == "keep" and "17(3)(e)" in ds[0].ground
    assert ds[1].action == "erase"


def test_transfer_gaps():
    ts = [Transfer("a", "EU", "IN", "pune"),
          Transfer("b", "EU", "US", "us", "DPF"),
          Transfer("c", "US", "IN", "pune", "", True)]
    assert [t.flow for t in gaps(ts, set())] == ["a", "b", "c"]
    assert [t.flow for t in gaps(ts, {"us"})] == ["a", "c"]
