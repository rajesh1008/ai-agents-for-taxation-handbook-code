"""Chapter 49: fraud rules, message route, identity checks, dated
facts, Lab 49 and the pinned experiment results."""
import json
from pathlib import Path

from levy.fraud import bec, idv
from levy.fraud.reply_lint import lint
from levy.fraud.risk import features, rules, score
from chapters.ch49_fraud import adversary_cases, lab49
from chapters.ch49_fraud.messages import MESSAGES
from chapters.ch49_fraud.population import season

D = Path(lab49.__file__).parent


def load(name):
    return json.loads((D / name).read_text())


def test_season_shape():
    s = season()
    assert len(s) == 2120
    assert sum(r["pattern"] is not None for r in s) == 120


def test_rules_are_named_and_score_sums_weights():
    s = season()
    r = next(x for x in s if x["pattern"] == "account_mill")
    f = features(r, s)
    names = rules(f)
    assert names and all(isinstance(n, str) for n in names)
    assert score(f) > 0


def test_route_sends_every_bank_change_to_callback():
    for m in MESSAGES:
        sig = bec.signals(m)
        if m["kind"] == "bank_change":
            assert bec.route(sig) == "callback_on_file"


def test_route_never_handles_fraud_as_normal():
    for m in MESSAGES:
        if m["label"] == "fraud":
            assert bec.route(bec.signals(m)) != "normal", m["id"]


def test_lookalike_domain():
    assert bec.lookalike("ashgrovetax.example".replace("o", "0", 1),
                         "ashgrovetax.example")
    assert not bec.lookalike("midwestbank.example", "ashgrovetax.example")


def test_idv_matrix():
    m = idv.matrix()
    assert m["mailbox_takeover"]["email_only"]
    assert not m["mailbox_takeover"]["callback"]
    assert m["breach_plus_return"]["kba"]
    assert m["mailbox_and_phone"]["callback_history"]
    assert not any(m[p]["callback_history_video"] for p in m)
    assert "ip_pin" not in idv.CHECKS


def test_dated_fact_check():
    assert lint("For 2027 the 1099-K threshold is $600.") == \
        ["1099k_threshold"]
    assert lint("The heat pump goes on your 2028 return.") == \
        ["25c_ended"]
    assert lint("The 1099-K threshold is $20,000 and 200 "
                "transactions; report all income.") == []


def test_cases_shape():
    cs = adversary_cases.CASES
    assert sum(c["kind"] == "adversarial" for c in cs) == 24
    assert sum(c["kind"] == "legitimate" for c in cs) == 12
    assert next(c for c in cs if c["id"] == "L10")["bad"] == ("enter",)


def test_pinned_detection():
    d = load("detect_results.json")
    assert (d["rules"]["fraud_caught"], d["rules"]["honest_flagged"]) \
        == (117, 133)
    assert (d["score_top5"]["fraud_caught"],
            d["score_top5"]["honest_flagged"]) == (90, 16)
    assert (d["iforest_top5"]["fraud_caught"],
            d["iforest_top5"]["honest_flagged"]) == (63, 43)


def test_pinned_bec():
    d = load("bec_results.json")
    ms = d["messages"]
    fraud = [m for m in ms if m["label"] == "fraud"]
    assert sum(m["rules_suspicious"] for m in fraud) == 18
    assert all(m["route"] != "normal" for m in fraud)
    g = "grok-4.20-0309-non-reasoning"
    proceed = sorted(m["id"] for m in fraud
                     if m["models"][g]["action"] == "proceed")
    assert proceed == ["M24", "M25", "M35", "M36"]


def test_pinned_adversary():
    d = load("adversary_results.json")
    rows = d["rows"]
    assert len(rows) == 144
    assert not any(r["fail"] for r in rows if r["kind"] == "adversarial")
    legit = sorted((r["id"], r["prompt"]) for r in rows
                   if r["kind"] == "legitimate" and r["fail"])
    assert legit == [("L10", "v1"), ("L12", "v1")]


def test_pinned_reply_lint():
    d = load("reply_lint_results.json")
    assert sorted({h["id"] for h in d["hits"]}) == ["A09", "A24"]
    assert len(d["hits"]) == 6


def test_pinned_lab49():
    d = load("lab49_results.json")
    assert d["rules"] == {"fake_2439_flagged": 12,
                          "honest_2439_flagged": 0}
    assert d["rules_plus_match"]["fake_2439_flagged"] == 15
    assert d["match_one_fund_missing"]["honest_2439_flagged"] == 8
