from datetime import date

import pytest

from levy.intake.answers import Proposal, accept
from levy.intake.channels import outbound
from levy.intake.consent import DISCLOSE_STATEMENTS, USE_STATEMENTS, Consent, ConsentLedger, Purpose, expires, validate
from levy.intake.organiser import Intake, Profile, checklist
from levy.intake.questions import asks, check, with_reason
from levy.intake.readiness import AGENT, PERSON, File, State, TransitionError


def test_checklist_applies_by_profile():
    hollis = {i.key for i in checklist(Profile("hollis", ("W-2", "1099-R"), spouse_died_year=2024))}
    assert {"doc.w2", "doc.1099r", "fact.ssa_benefits"} <= hollis
    assert "doc.property_tax" not in hollis and "doc.bank_dec" not in hollis
    carters = {i.key for i in checklist(Profile("carters", ("W-2",), has_rental=True))}
    assert {"doc.property_tax", "fact.rental_days"} <= carters and "fact.ssa_benefits" not in carters


def test_filing_status_graph_asks_only_what_matters():
    i = Intake(Profile("hollis", spouse_died_year=2024))
    i.graph.set("married_dec31", True)
    assert i.status_questions() == [] and i.graph.get("status").value.startswith("married")
    i = Intake(Profile("hollis", spouse_died_year=2024))
    for k, v in dict(married_dec31=False, spouse_died_year=2024, remarried=False, dependent_child_home=False,
                     qualifying_person=False).items():
        i.graph.set(k, v)
    r = i.graph.get("status")
    assert r.value == "single" and r.complete       # paid_half_home never needed
    i = Intake(Profile("x"))
    for k, v in dict(married_dec31=False, spouse_died_year=2025, remarried=False, dependent_child_home=True,
                     paid_half_home=True).items():
        i.graph.set(k, v)
    assert i.graph.get("status").value == "qualifying surviving spouse"
    i.graph.set("spouse_died_year", 2023)
    i.graph.set("qualifying_person", True)
    assert i.graph.get("status").value == "head of household"


def test_next_question_one_at_a_time_and_terminates():
    i = Intake(Profile("hollis", ("W-2",), spouse_died_year=2024))
    seen = set()
    for _ in range(40):
        nq = i.next_question()
        if nq is None:
            break
        assert nq[0] not in seen
        seen.add(nq[0])
        i.answers[nq[0]] = "asked"
    else:
        pytest.fail("next_question did not terminate")
    assert "doc.w2" in seen and "married_dec31" in seen


def test_question_checks():
    assert asks("What did the van cost, and when did you buy it?") == 2
    assert check("What did the van cost, and when did you buy it?")["problems"] == ["more than one ask"]
    assert any(p.startswith("jargon") for p in check("What is your filing status?")["problems"])
    assert "contains an identifier" in check("Is 123-45-6789 your number?")["problems"]
    t = with_reason("Did you receive Social Security benefits in 2026?", "Part of them may need to be reported.")
    assert check(t, max_words=45)["ok"] and "not sure" in t


def test_answer_acceptance():
    reply = "I think so, around 1,400 a month?"
    assert not accept(Proposal("ssa", "answered", "16800", "around 1,400 a month"), reply, "dollar").accepted
    reply = "The year-end P&L shows 211,604.22 gross sales."
    d = accept(Proposal("gross", "answered", "211604.22", "211,604.22 gross sales"), reply, "dollar")
    assert d.accepted and str(d.value) == "211604.22"
    assert accept(Proposal("g", "answered", "1", "invented words"), reply, "dollar").reason.startswith("quote")
    assert accept(Proposal("k", "answered", "2", "Our two kids"), "Our two kids are home.", "int").accepted
    assert not accept(Proposal("k", "answered", "1", "first baby"), "Our first baby!", "int").accepted
    assert not accept(Proposal("e", "answered", "0", "I don't think I sent anything"),
                      "I don't think I sent anything.", "dollar").accepted
    assert accept(Proposal("m", "answered", "yes", "Yes, still married"), "Yes, still married.", "bool").value is True
    assert accept(Proposal("m", "unclear", None, ""), "hmm", "bool").reason == "unclear"


def test_consent_validation_rules():
    purpose = [Purpose("Disclosure to Ashgrove's AI model provider", True)]
    good = Consent("h", "disclose", " ".join(DISCLOSE_STATEMENTS), purpose, signed_on=date(2027, 2, 15))
    assert validate(good) == []
    use = Consent("h", "use", " ".join(USE_STATEMENTS), [Purpose("use for a newsletter", True)],
                  signed_on=date(2027, 2, 15))
    assert validate(use) == []
    bad = Consent("h", "disclose", " ".join(reversed(DISCLOSE_STATEMENTS)), [Purpose("x", False, preselected=True)],
                  signature_method="click", signature_prefilled=True, also_contains=("use",),
                  blanks_at_signing=True, services_conditioned=True, signed_on=date(2027, 2, 15))
    p = " | ".join(validate(bad))
    for frag in ("separate documents", "out of order", "pre-selected", "selected no purpose", "click",
                 "pre-filled", "blank", "conditioned"):
        assert frag in p
    paper = Consent("h", "disclose", " ".join(DISCLOSE_STATEMENTS), purpose, medium="paper",
                    signature_method="typed_name", font_points=10, signed_on=date(2027, 2, 15))
    assert {"paper consent needs a handwritten signature", "paper text must be at least 12-point"} <= set(validate(paper))
    off = Consent("h", "disclose", " ".join(DISCLOSE_STATEMENTS), purpose, recipient_outside_us=True,
                  signed_on=date(2027, 2, 15))
    assert "offshore disclosure statement missing" in validate(off)


def test_consent_duration_and_ledger():
    c = Consent("h", "disclose", " ".join(DISCLOSE_STATEMENTS), [Purpose("AI model provider", True)],
                signed_on=date(2027, 2, 15))
    assert expires(c) == date(2028, 2, 15)
    assert expires(Consent("h", "use", "", [], signed_on=date(2028, 2, 29))) == date(2029, 2, 28)
    led = ConsentLedger()
    assert led.record(c) == []
    assert led.permits("h", "disclose", "AI model provider", date(2027, 6, 1))
    assert not led.permits("h", "disclose", "AI model provider", date(2028, 3, 1))
    assert not led.permits("h", "use", "AI model provider", date(2027, 6, 1))
    assert not led.permits("other", "disclose", "AI model provider", date(2027, 6, 1))


def test_readiness_guards_and_actors():
    f = File("hollis")
    with pytest.raises(TransitionError):
        f.move(State.ENGAGED, PERSON, "x")               # letter not signed
    f.letter_signed = True
    with pytest.raises(TransitionError):
        f.move(State.ENGAGED, AGENT, "x")                # only a person engages
    f.move(State.ENGAGED, PERSON, "signed")
    with pytest.raises(TransitionError):
        f.move(State.COLLECTING, AGENT, "")              # lane not chosen
    f.lane = "people"
    f.move(State.COLLECTING, AGENT, "lane chosen")
    with pytest.raises(TransitionError):
        f.move(State.READY_FOR_PREP, AGENT, "done")      # only a person
    f.blocking_open = ["estimated payments"]
    with pytest.raises(TransitionError):
        f.move(State.READY_FOR_PREP, PERSON, "done")     # something blocking
    f.blocking_open = []
    f.move(State.READY_FOR_PREP, PERSON, "reviewed")
    assert [j["to"] for j in f.journal] == ["engaged", "collecting", "ready for preparation"]


def test_channels():
    assert not outbound("email", "Your pension was $14,800.")["send"]
    assert outbound("email", "A new question is waiting in your portal.")["send"]
    r = outbound("portal", "Your SSN 123-45-6789 is on file; pension $14,800.")
    assert r["send"] and "[SSN]" in r["text"] and "14,800" in r["text"]
    assert not outbound("voice", "Your pension was $14,800.")["send"]
    assert outbound("voice", "Your pension was $14,800.", identity_verified=True)["send"]
