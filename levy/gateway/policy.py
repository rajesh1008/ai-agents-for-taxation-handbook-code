"""Gateway policy (Chapter 57).

decide() runs every rule and returns every reason a request fails, so
the log shows all of them, not just the first. Rules:
  G1 tags      unit, kind, stage and system present
  G2 pinned    the model slug is a dated version, never an alias
  G3 approved  the model is approved for the task by a gold set
  G4 identifiers  no raw SSN, ITIN or EIN in the text (Chapter 45
               tokenises them before any model sees them)
  G5 consent   return information goes to a cloud model only with the
               client's consent on file (Chapter 55)
  G6 residency a client or task marked us_only uses an endpoint that
               guarantees US processing, or a local model
  G7 budget    the meter allows the call (Chapter 56)
check_response() compares the model the provider says it used with the
model requested; a difference means a redirect or a silent change.
"""
from dataclasses import dataclass, field

from levy.gateway.catalogue import CATALOGUE, is_pinned
from levy.security.pii import detect_all_v2

IDENTIFIERS = {"SSN", "ITIN", "EIN"}
# Chapter 65: a group with Indian, UK and EU data needs those
# identifiers too. Callers pass this set for group work; the US
# default is unchanged.
GROUP_IDENTIFIERS = IDENTIFIERS | {"PAN", "AADHAAR", "NINO", "IBAN"}


@dataclass
class Request:
    task: str
    model: str
    endpoint: str
    text: str
    unit: str = None
    kind: str = None
    stage: str = None
    system: str = None
    client: str = None
    return_info: bool = False
    consent: bool = False
    us_only: bool = False


@dataclass
class Decision:
    allow: bool
    reasons: list = field(default_factory=list)


def identifiers_in(text, kinds=None):
    kinds = IDENTIFIERS if kinds is None else kinds
    return sorted({s.kind for s in detect_all_v2(text)
                   if s.kind in kinds})


def decide(r, meter=None, t=0.0, usd=0.0, tokens=0, catalogue=CATALOGUE,
           identifiers=None):
    why = []
    if not (r.unit and r.kind and r.stage and r.system):
        why.append("G1 tags")
    if not is_pinned(r.model):
        why.append("G2 pinned")
    m = catalogue.get(r.model)
    if m is None or r.task not in m.tasks:
        why.append("G3 approved")
    if identifiers_in(r.text, identifiers):
        why.append("G4 identifiers")
    cloud = m is None or m.where == "cloud"
    if r.return_info and cloud and not r.consent:
        why.append("G5 consent")
    if r.us_only and cloud and r.endpoint != "us":
        why.append("G6 residency")
    if m is not None and r.endpoint not in m.endpoints:
        why.append("G6 residency")
    if meter is not None and not why:
        d = meter.request(t, r.unit, r.stage, tokens, usd)
        if d != "allow":
            why.append("G7 budget:" + d)
    return Decision(not why, sorted(set(why)))


def check_response(requested, reported):
    """None if the provider ran the model asked for, else a finding."""
    if reported == requested:
        return None
    return {"requested": requested, "reported": reported,
            "finding": "model changed by provider"}
