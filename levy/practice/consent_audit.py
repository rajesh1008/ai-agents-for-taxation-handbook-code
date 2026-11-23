"""Section 7216 consent audit over real flows (Chapter 51).

Chapter 23 checks a consent form. This module checks the other half:
every disclosure or use the firm's systems actually made, against the
consents on file on that day. Rules encoded (26 CFR 301.7216-2, -3):

- disclosure to the IRS, and work by the firm's own staff in the
  United States, need no consent (-2(b), -2(c)(2));
- a US preparer providing auxiliary services that are not substantive
  determinations needs no consent (-2(d)(1));
- any recipient outside the United States needs a disclosure consent
  before the disclosure (-2(c)(2), -2(d), -3(a)(3)(i)(D));
- a Form 1040 filer's SSN may not go abroad unless both sides keep an
  adequate data protection safeguard and the consent says so
  (-3(b)(4)); Ashgrove masks instead, so any unmasked SSN is a finding;
- a use other than preparing the return needs a use consent;
- Ashgrove's policy (Chapter 23) treats its model provider as needing
  a disclosure consent.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable, List, Optional, Tuple

from levy.intake.consent import ConsentLedger

NO_CONSENT = {"irs_efile", "firm_us_staff", "court_order"}


@dataclass(frozen=True)
class Flow:
    client_id: str
    on: date
    recipient: str        # see RULES below
    act: str              # "disclose" or "use"
    purpose: str          # matched against consent purpose text
    fields: frozenset     # e.g. {"income", "ssn_masked"}
    form_1040: bool = True
    substantive: bool = False
    source: str = ""      # system that made the flow


@dataclass(frozen=True)
class Finding:
    flow: Flow
    rule: str
    detail: str


def required(f: Flow) -> Optional[Tuple[str, str]]:
    """(consent kind, rule) the flow needs, or None."""
    if f.act == "use":
        if f.purpose == "prepare":
            return None
        return ("use", "use other than preparation: 301.7216-3")
    if f.recipient in NO_CONSENT:
        return None
    if f.recipient == "preparer_us":
        if f.substantive:
            return ("disclose", "substantive: outside -2(d)(1)")
        return None
    if f.recipient in ("preparer_offshore", "firm_offshore_staff"):
        return ("disclose", "outside the US: -2(c)(2), -2(d)")
    if f.recipient == "model_provider":
        return ("disclose", "firm policy, Chapter 23")
    return ("disclose", "third party: 301.7216-3")


def audit(flows: Iterable[Flow],
          ledger: ConsentLedger) -> List[Finding]:
    out: List[Finding] = []
    for f in flows:
        offshore = f.recipient in ("preparer_offshore",
                                   "firm_offshore_staff")
        if offshore and f.form_1040 and "ssn" in f.fields:
            out.append(Finding(f, "301.7216-3(b)(4)",
                               "unmasked SSN sent abroad"))
        need = required(f)
        if need is None:
            continue
        kind, rule = need
        if not ledger.permits(f.client_id, kind, f.purpose, f.on):
            out.append(Finding(f, rule,
                               f"no valid {kind} consent on {f.on}"))
    return out
