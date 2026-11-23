"""Section 7216 consent at intake, checked against Rev. Proc. 2013-14.

The revenue procedure governs consents to use or disclose Form 1040 series
return information. This module checks the format rules a program can check:
separate documents for use and disclosure, the mandatory statements in their
sequence, affirmative selection of each purpose, the signature method, no
blanks or edits after signing, the offshore statements, and duration (one year
from signature when none is stated). A lawyer still approves the wording.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional, Tuple

TIGTA = ("If you believe your tax return information has been disclosed or used improperly in a manner "
         "unauthorized by law or without your permission, you may contact the Treasury Inspector General "
         "for Tax Administration (TIGTA) by telephone at 1-800-366-4484, or by email at complaints@tigta.treas.gov.")

USE_STATEMENTS = [
    "Federal law requires this consent form be provided to you.",
    "Unless authorized by law, we cannot use your tax return information for purposes other than the "
    "preparation and filing of your tax return without your consent.",
    "You are not required to complete this form to engage our tax return preparation services.",
    "If we obtain your signature on this form by conditioning our tax return preparation services on "
    "your consent, your consent will not be valid.",
    "Your consent is valid for the amount of time that you specify.",
    "If you do not specify the duration of your consent, your consent is valid for one year from the "
    "date of signature.",
    TIGTA,
]

DISCLOSE_STATEMENTS = [
    "Federal law requires this consent form be provided to you.",
    "Unless authorized by law, we cannot disclose your tax return information to third parties for "
    "purposes other than the preparation and filing of your tax return without your consent.",
    "If you consent to the disclosure of your tax return information, Federal law may not protect your "
    "tax return information from further use or distribution.",
    "You are not required to complete this form to engage our tax return preparation services.",
    "If we obtain your signature on this form by conditioning our tax return preparation services on "
    "your consent, your consent will not be valid.",
    "If you agree to the disclosure of your tax return information, your consent is valid for the "
    "amount of time that you specify.",
    "If you do not specify the duration of your consent, your consent is valid for one year from the "
    "date of signature.",
    TIGTA,
]

OFFSHORE_NO_SSN = ("This consent to disclose may result in your tax return information being disclosed to "
                   "a tax return preparer located outside the United States.")

SIGNATURE_METHODS = {"handwritten", "pin", "typed_name", "shared_secret"}


@dataclass
class Purpose:
    text: str
    selected_by_taxpayer: bool       # the taxpayer ticked it; never pre-ticked
    preselected: bool = False


@dataclass
class Consent:
    client_id: str
    kind: str                        # "use" or "disclose"
    text: str
    purposes: List[Purpose]
    medium: str = "electronic"       # "paper" or "electronic"
    signature_method: str = "typed_name"
    signature_prefilled: bool = False
    signed_on: Optional[date] = None
    duration_until: Optional[date] = None
    blanks_at_signing: bool = False
    edited_after_signing: bool = False
    recipient_outside_us: bool = False
    ssn_included: bool = False
    entire_return: bool = False
    offers_limited_disclosure: bool = False
    also_contains: Tuple[str, ...] = ()    # other kinds in the same document, e.g. ("disclose",)
    font_points: Optional[int] = None      # paper only
    services_conditioned: bool = False


def _in_sequence(text: str, statements: List[str]) -> List[str]:
    norm = " ".join(text.split())
    problems, pos = [], 0
    for s in statements:
        i = norm.find(s, pos)
        if i < 0:
            problems.append(("missing or out of order: " + s[:60] + "...") if norm.find(s) < 0
                            else "out of order: " + s[:60] + "...")
        else:
            pos = i + len(s)
    return problems


def validate(c: Consent) -> List[str]:
    p: List[str] = []
    if c.kind not in ("use", "disclose"):
        p.append("kind must be use or disclose")
        return p
    other = "disclose" if c.kind == "use" else "use"
    if other in c.also_contains:
        p.append("use and disclosure consents must be separate documents")
    p += _in_sequence(c.text, USE_STATEMENTS if c.kind == "use" else DISCLOSE_STATEMENTS)
    if not c.purposes:
        p.append("no purpose stated")
    for pu in c.purposes:
        if pu.preselected:
            p.append(f"purpose pre-selected (opt-out is not permitted): {pu.text[:50]}")
    if not any(pu.selected_by_taxpayer for pu in c.purposes):
        p.append("taxpayer selected no purpose")
    if c.medium == "paper":
        if c.signature_method != "handwritten":
            p.append("paper consent needs a handwritten signature")
        if c.font_points is not None and c.font_points < 12:
            p.append("paper text must be at least 12-point")
    else:
        if c.signature_method not in SIGNATURE_METHODS - {"handwritten"}:
            p.append(f"electronic signature method not permitted: {c.signature_method}")
        if c.signature_prefilled:
            p.append("signature value was pre-filled; the taxpayer must type it")
    if c.signed_on is None:
        p.append("not signed")
    if c.blanks_at_signing:
        p.append("blank spaces at signing")
    if c.edited_after_signing:
        p.append("altered after signing")
    if c.kind == "disclose" and c.recipient_outside_us:
        if c.ssn_included:
            p.append("offshore disclosure with SSN needs the long statement and adequate safeguards on both sides")
        elif OFFSHORE_NO_SSN not in " ".join(c.text.split()):
            p.append("offshore disclosure statement missing")
    if c.kind == "disclose" and c.entire_return and not c.offers_limited_disclosure:
        p.append("entire-return disclosure must offer a more limited disclosure")
    if c.services_conditioned:
        p.append("services conditioned on consent: consent is not valid")
    return p


def expires(c: Consent) -> Optional[date]:
    if c.signed_on is None:
        return None
    if c.duration_until:
        return c.duration_until
    try:
        return c.signed_on.replace(year=c.signed_on.year + 1)
    except ValueError:                       # 29 February
        return c.signed_on.replace(year=c.signed_on.year + 1, day=28)


@dataclass
class ConsentLedger:
    consents: List[Consent] = field(default_factory=list)

    def record(self, c: Consent) -> List[str]:
        problems = validate(c)
        if not problems:
            self.consents.append(c)
        return problems

    def permits(self, client_id: str, kind: str, purpose_word: str, on: date) -> bool:
        for c in self.consents:
            if c.client_id != client_id or c.kind != kind:
                continue
            if not (c.signed_on <= on <= expires(c)):
                continue
            if any(pu.selected_by_taxpayer and purpose_word.lower() in pu.text.lower() for pu in c.purposes):
                return True
        return False
