"""Which privacy and security regimes apply to a flow (Chapter 53).

A flow is one kind of personal data about one kind of person, held for
one controller and processed in one place. applicable() returns the
regimes that attach, each with the role Ashgrove plays and the
provision that brings it in. The rules encoded here are a reading of
the sources in chapters/ch53_privacy/sources/sources.txt, made for a
synthetic firm; they are a map for counsel to check, not advice.

Encoded readings:
- FTC Safeguards Rule: Ashgrove US holds customer information about
  its own individual clients (16 CFR 314; Chapter 52).
- 26 U.S.C. 7216: return information held by Ashgrove as preparer.
- GDPR: Art. 3(2)(a) when Ashgrove offers its services to a person in
  the Union; as processor under Art. 28 for an EU controller.
- UK GDPR: the same tests for the United Kingdom.
- DPDP Act: processing in India, or outside India in connection
  with offering services to data principals in India (s.3(b)). Where the data principals are outside
  India and the processing is under a contract with a person outside
  India, s.17(1)(d) leaves only s.8(1) and 8(5) (security, Rule 6).
- CERT-In Directions: any incident on systems in India.
- Indiana CDPA: IC 24-15-1-1(b)(2) exempts financial institutions.
- CCPA: applies only to a "business" over the revenue threshold.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

EU = {"DE", "FR", "NL", "IE", "ES", "IT", "AT", "BE"}
CCPA_REVENUE = 26_625_000


@dataclass(frozen=True)
class Flow:
    subject: str          # "client", "client_employee", "staff"
    residence: str        # ISO country, or "US-IN", "US-CA" for states
    controller: str       # "ashgrove", or a client entity name
    controller_country: str
    processed_in: str     # "US" or "IN"
    data: str             # "return", "payroll", "contact", "logs"


@dataclass(frozen=True)
class Regime:
    name: str
    role: str
    basis: str


def _in_eu(c: str) -> bool:
    return c in EU


def applicable(f: Flow, firm_revenue: int = 9_400_000) -> List[Regime]:
    out: List[Regime] = []
    own = f.controller == "ashgrove"
    if own and f.subject == "client":
        out.append(Regime("FTC Safeguards", "financial institution",
                          "16 CFR 314.2(h)(2)(viii)"))
        if f.data == "return":
            out.append(Regime("IRC 7216", "preparer",
                              "26 U.S.C. 7216; 301.7216-2"))
    if own and _in_eu(f.residence):
        out.append(Regime("GDPR", "controller", "Art. 3(2)(a)"))
    if not own and _in_eu(f.controller_country):
        out.append(Regime("GDPR", "processor", "Art. 3(1), 28"))
    if own and f.residence == "GB":
        out.append(Regime("UK GDPR", "controller", "Art. 3(2)(a)"))
    if not own and f.controller_country == "GB":
        out.append(Regime("UK GDPR", "processor", "Art. 3(1), 28"))
    if f.processed_in == "IN":
        outside = f.residence != "IN" and f.controller_country != "IN"
        if outside:
            out.append(Regime("DPDP", "s.17(1)(d): s.8(1), 8(5) only",
                              "DPDP Act s.17(1)(d); Rule 6"))
        else:
            out.append(Regime("DPDP", "processor" if not own
                              else "fiduciary", "DPDP Act s.3"))
        out.append(Regime("CERT-In", "service provider in India",
                          "IT Act s.70B(6), Directions 2022"))
    elif own and f.residence == "IN":
        out.append(Regime("DPDP", "fiduciary",
                          "DPDP Act s.3(b): services offered in India"))
    if f.residence == "US-IN" and own:
        out.append(Regime("Indiana breach", "data base owner",
                          "IC 24-4.9"))
    if f.residence == "US-CA" and own and firm_revenue > CCPA_REVENUE:
        out.append(Regime("CCPA", "business",
                          "Civ. Code 1798.140(d); 1798.145(e)"))
    return out


def exempt(f: Flow) -> List[Regime]:
    """Regimes considered and excluded, with the reason."""
    out = []
    if f.residence == "US-IN" and f.controller == "ashgrove":
        out.append(Regime("Indiana CDPA", "exempt",
                          "IC 24-15-1-1(b)(2) financial institution"))
    if f.residence == "US-CA" and f.controller == "ashgrove":
        out.append(Regime("CCPA", "not a business; GLBA data",
                          "1798.140(d)(1)(A); 1798.145(e)"))
    return out
