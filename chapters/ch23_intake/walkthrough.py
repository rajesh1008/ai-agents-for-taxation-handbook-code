"""Margaret Hollis's intake, rehearsed end to end with no model calls.

Consent forms are checked against Rev. Proc. 2013-14; organiser items and the
filing-status graph decide the next question; replies pass through
levy.intake.answers.accept (the proposals below are what a model would return);
the file moves through the readiness states with guards and actors.

    python -m chapters.ch23_intake.walkthrough
"""
from datetime import date
from pathlib import Path

from levy.intake.answers import Proposal, accept
from levy.intake.channels import outbound
from levy.intake.consent import DISCLOSE_STATEMENTS, Consent, ConsentLedger, Purpose, validate
from levy.intake.organiser import Intake, Profile
from levy.intake.questions import check
from levy.intake.readiness import AGENT, PERSON, File, State, TransitionError

HERE = Path(__file__).parent
OUT = []


def say(*a):
    line = " ".join(str(x) for x in a)
    OUT.append(line)
    print(line)


PURPOSE = ("Disclosure of my tax return information to Ashgrove's contracted AI model provider, located in the "
           "United States, to help prepare my 2026 return")


def consents():
    good = Consent("hollis", "disclose", " ".join(DISCLOSE_STATEMENTS), [Purpose(PURPOSE, True)],
                   signature_method="typed_name", signed_on=date(2027, 2, 15))
    opt_out = Consent("hollis", "disclose", " ".join(DISCLOSE_STATEMENTS), [Purpose(PURPOSE, True, preselected=True)],
                      signature_method="click", signature_prefilled=True, signed_on=date(2027, 2, 15))
    combined = Consent("hollis", "disclose", " ".join(DISCLOSE_STATEMENTS[:3]), [Purpose(PURPOSE, True)],
                       also_contains=("use",), signed_on=date(2027, 2, 15), services_conditioned=True)
    for name, c in (("Ashgrove form", good), ("vendor's default screen", opt_out), ("combined form", combined)):
        problems = validate(c)
        say(f"consent check, {name}: {len(problems)} problem(s)")
        for p in problems:
            say("   -", p)
    return good


def main():
    say("== Monday 15 February 2027: consent ==")
    ledger = ConsentLedger()
    good = consents()
    ledger.record(good)
    say("permits AI provider disclosure on 16 Feb 2027:", ledger.permits("hollis", "disclose", "AI model provider", date(2027, 2, 16)))
    say("permits AI provider disclosure on 16 Feb 2028:", ledger.permits("hollis", "disclose", "AI model provider", date(2028, 2, 16)))

    f = File("hollis", letter_signed=True)
    f.move(State.ENGAGED, PERSON, "engagement letter signed 15 Feb 2027")
    f.lane = "agent" if ledger.permits("hollis", "disclose", "AI model provider", date(2027, 2, 15)) else "people"
    f.move(State.COLLECTING, AGENT, f"lane: {f.lane}")
    say("state:", f.state.value, "| lane:", f.lane)

    say("\n== Organiser and questions ==")
    intake = Intake(Profile("hollis", ("W-2", "1099-R"), spouse_died_year=2024))
    intake.answers["doc.w2"] = "received"
    intake.answers["doc.1099r"] = "received"
    intake.answers["contact.confirmed"] = True
    say("organiser items for Margaret:", [i.key for i in intake.open_items()] + ["doc.w2 (received)", "doc.1099r (received)"])
    say("filing-status facts that could change the answer:", intake.status_questions())

    replies = {
        "fact.ssa_benefits": ("No. I haven't applied yet; I'm waiting until 67.",
                              Proposal("fact.ssa_benefits", "answered", "0", "No. I haven't applied yet"), "dollar"),
        "fact.estimated_payments": ("I don't think I sent anything, maybe my son did?",
                                    Proposal("fact.estimated_payments", "answered", "0", "I don't think I sent anything"), "dollar"),
        "married_dec31": ("No, I'm a widow.", Proposal("married_dec31", "answered", "no", "No, I'm a widow."), "bool"),
        "spouse_died_year": ("My husband died in 2024.", Proposal("spouse_died_year", "answered", "2024", "died in 2024"), "int"),
        "remarried": ("No.", Proposal("remarried", "answered", "no", "No."), "bool"),
        "dependent_child_home": ("No, my son has his own place.",
                                 Proposal("dependent_child_home", "answered", "no", "No, my son has his own place."), "bool"),
        "qualifying_person": ("No, I live alone.", Proposal("qualifying_person", "answered", "no", "No, I live alone."), "bool"),
    }
    asked = 0
    while True:
        nq = intake.next_question()
        if nq is None:
            break
        key, text = nq
        if key not in replies:
            intake.answers[key] = "skipped in rehearsal"
            continue
        asked += 1
        q = check(text, max_words=45)
        f.move(State.WAITING_ON_CLIENT, AGENT, f"asked {key}")
        reply, prop, kind = replies[key]
        d = accept(prop, reply, kind)
        f.move(State.COLLECTING, AGENT, "reply received")
        say(f"Q{asked} [{key}] {text}  (asks={q['asks']}, ease={q['reading_ease']})")
        say(f"    reply: {reply!r} -> {'accepted ' + str(d.value) if d.accepted else 'NOT accepted: ' + d.reason}")
        if d.accepted:
            if key in intake.graph.d.facts:
                intake.graph.set(key, d.value)
            else:
                intake.answers[key] = d.value
        else:
            intake.answers[key] = "follow-up for a person"
            f.blocking_open.append(f"{key}: {d.reason}")
    say("filing status:", intake.graph.get("status"))
    fs_asked = sum(1 for k in replies if k in intake.graph.d.facts)
    say(f"filing-status questions asked: {fs_asked} of 6 (the graph made the rest irrelevant); "
        f"organiser questions asked: {asked - fs_asked}; skipped in rehearsal: "
        + ", ".join(k for k, v in intake.answers.items() if v == "skipped in rehearsal"))

    say("\n== Readiness ==")
    try:
        f.move(State.READY_FOR_PREP, AGENT, "agent thinks it is done")
    except TransitionError as e:
        say("agent ->", State.READY_FOR_PREP.value, "refused:", e)
    try:
        f.move(State.READY_FOR_PREP, PERSON, "Rebecca reviewed")
    except TransitionError as e:
        say("person ->", State.READY_FOR_PREP.value, "refused:", e, "| blocking:", f.blocking_open)
    f.move(State.NEEDS_PERSON, AGENT, "estimated payments answer hedged")
    say("state:", f.state.value)
    # Rebecca phones Margaret (voice: call-back first), confirms with the IRS account transcript
    say("voice before call-back:", outbound("voice", "Your pension was $14,800.")["problems"])
    say("email with an amount:", outbound("email", "We show no estimated payments of $0 for 2026.")["problems"])
    f.blocking_open.clear()
    intake.answers["fact.estimated_payments"] = "0 (confirmed by Rebecca against the IRS account transcript)"
    f.move(State.COLLECTING, PERSON, "Rebecca confirmed no 2026 estimated payments on the account transcript")
    f.move(State.READY_FOR_PREP, PERSON, "nothing blocking; Rebecca reviewed the intake record")
    say("state:", f.state.value)
    say("\njournal:")
    for j in f.journal:
        say(f"  {j['from']:>20} -> {j['to']:<22} {j['actor']:<7} {j['reason']}")
    (HERE / "walkthrough_output.txt").write_text("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
