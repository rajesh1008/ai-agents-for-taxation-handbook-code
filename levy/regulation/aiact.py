"""EU AI Act classification for one AI system (Chapter 54).

classify() reads a System and returns the Obligations the Act puts on
the firm for it, each with the provision, the reason and the date it
applies from. The rules encoded:

- Scope, Art 2(1)(c): a provider or deployer outside the Union is in
  scope where the system's output is used in the Union.
- Prohibited practices, Art 5: flagged only when the System says so;
  nothing at a tax firm should reach this branch.
- High-risk, Art 6(2) and Annex III, with the Art 6(3) derogation
  (narrow procedural task, improving a completed human activity,
  detecting patterns without replacing human assessment, preparatory
  task) and its override: profiling of natural persons is always
  high-risk.
- Deployer duties, Art 26(1), (2), (5), (6), (7), (11); the right to
  an explanation, Art 86; provider duties summarised as Art 16.
- Transparency, Art 50(1) and (2) for providers, 50(4) for deployers
  with its human-review exception.
- AI literacy, Art 4, as simplified by the Omnibus.

Dates follow the Omnibus as adopted (in force 27 July 2026): Annex III
from 2 December 2027, Art 50 from 2 August 2026 with Art 50(2) for
generative systems already on the market from 2 December 2026.
Nothing here decides a borderline case; `note` says where judgement
was used.
"""
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional, Tuple

ANNEX_III = {
    "1(a)": "remote biometric identification",
    "3(a)": "admission to education or training",
    "4(a)": "recruitment or selection of natural persons",
    "4(b)": "work relationships: terms, promotion, termination, "
            "task allocation on behaviour or traits, monitoring",
    "5(a)": "public assistance benefits (public authorities)",
    "5(b)": "creditworthiness or credit score of natural persons",
    "5(c)": "life and health insurance risk and pricing",
    "6(e)": "law enforcement profiling",
    "8(a)": "assisting a judicial authority",
}
DEROGATIONS = {
    "a": "narrow procedural task",
    "b": "improves a previously completed human activity",
    "c": "detects patterns without replacing human assessment",
    "d": "preparatory task to an Annex III assessment",
}
DATES = {
    "art4": date(2025, 2, 2),
    "art5": date(2025, 2, 2),
    "art50": date(2026, 8, 2),
    "art50_2_existing": date(2026, 12, 2),
    "annex_iii": date(2027, 12, 2),
    "annex_i": date(2028, 8, 2),
}


@dataclass(frozen=True)
class System:
    key: str
    name: str
    purpose: str
    role: str = "deployer"          # provider | deployer | both
    output_in_eu: bool = False      # Art 2(1)(c)
    annex_iii: Optional[str] = None  # key in ANNEX_III
    derogation: Optional[str] = None  # key in DEROGATIONS
    profiling: bool = False         # GDPR Art 4(4) sense
    interacts: bool = False         # talks directly to people
    generates: bool = False         # synthetic text, audio, image
    assistive_edit: bool = False    # Art 50(2) exception
    publishes_public_interest: bool = False  # Art 50(4)
    editorial_review: bool = False  # Art 50(4) exception
    at_workplace: bool = False      # Art 26(7)
    decides_on_people: bool = False  # Art 26(11), Art 86
    on_market_before: Optional[date] = None
    prohibited: Optional[str] = None


@dataclass(frozen=True)
class Obligation:
    provision: str
    duty: str
    applies_from: date
    reason: str


@dataclass
class Result:
    key: str
    in_scope: bool
    tier: str                       # out | prohibited | high | limited | minimal
    obligations: List[Obligation] = field(default_factory=list)
    note: str = ""

    def due_by(self, day: date) -> List[Obligation]:
        return [o for o in self.obligations if o.applies_from <= day]


def high_risk(s: System) -> Tuple[bool, str]:
    """Art 6(2)-(3) for an Annex III system."""
    if not s.annex_iii:
        return False, "not listed in Annex III"
    point = f"Annex III {s.annex_iii} ({ANNEX_III[s.annex_iii]})"
    if s.profiling:
        return True, point + "; profiling, so Art 6(3) cannot apply"
    if s.derogation:
        return False, (point + "; Art 6(3)(" + s.derogation + ") "
                       + DEROGATIONS[s.derogation]
                       + "; assessment to be documented, Art 6(4)")
    return True, point


def classify(s: System) -> Result:
    if not s.output_in_eu:
        return Result(s.key, False, "out",
                      note="output not used in the Union, Art 2(1)(c)")
    r = Result(s.key, True, "minimal")
    ob = r.obligations
    ob.append(Obligation("Art 4", "measures to support staff AI literacy; no level guaranteed",
                         DATES["art4"], "every provider and deployer"))
    if s.prohibited:
        r.tier = "prohibited"
        ob.append(Obligation("Art 5", "stop using the system",
                             DATES["art5"], s.prohibited))
        return r
    hr, why = high_risk(s)
    if hr:
        r.tier = "high"
        d = DATES["annex_iii"]
        if s.role in ("provider", "both"):
            ob.append(Obligation(
                "Art 16", "provider duties: risk management, data "
                "governance, documentation, logs, oversight design, "
                "conformity assessment, registration", d, why))
        ob.append(Obligation("Art 26(1)-(2)",
                             "use per instructions; assign competent "
                             "human oversight", d, why))
        ob.append(Obligation("Art 26(5)-(6)",
                             "monitor; keep logs at least six months",
                             d, why))
        if s.at_workplace:
            ob.append(Obligation("Art 26(7)",
                                 "inform workers and representatives "
                                 "before use", d, why))
        if s.decides_on_people:
            ob.append(Obligation("Art 26(11)",
                                 "inform people they are subject to "
                                 "the system", d, why))
            ob.append(Obligation("Art 86",
                                 "explain the system's role in a "
                                 "decision on request", d, why))
    elif s.annex_iii:
        r.note = why
    lim = False
    if s.interacts and s.role in ("provider", "both"):
        lim = True
        ob.append(Obligation("Art 50(1)",
                             "design so people know they are talking "
                             "to an AI system", DATES["art50"],
                             "interacts directly with natural persons"))
    if s.generates and s.role in ("provider", "both") \
            and not s.assistive_edit:
        lim = True
        d = DATES["art50"]
        if s.on_market_before and s.on_market_before < DATES["art50"]:
            d = DATES["art50_2_existing"]
        ob.append(Obligation("Art 50(2)",
                             "mark outputs as machine-readable "
                             "synthetic content", d,
                             "generates synthetic text or audio"))
    if s.publishes_public_interest and not s.editorial_review:
        lim = True
        ob.append(Obligation("Art 50(4)",
                             "disclose AI-generated public-interest "
                             "text", DATES["art50"],
                             "no human review or editorial control"))
    if r.tier == "minimal" and lim:
        r.tier = "limited"
    return r


def summary(results):
    out = {}
    for r in results:
        out[r.tier] = out.get(r.tier, 0) + 1
    return out
