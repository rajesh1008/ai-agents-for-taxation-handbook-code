"""Engagement letter clauses and separate consents for one client.

clauses() reads a Client and returns the Clauses its letter needs,
each with the reason and the source, and consents() the documents
that must be signed apart from the letter. The rules:

- 7216: for Form 1040-series return information, consent to a
  disclosure (to Pune, or to a model provider that isn't acting as
  Ashgrove's auxiliary under 301.7216-2) is a separate document in the
  Rev. Proc. 2013-14 format, signed by each taxpayer on a joint
  return; disclosure outside the US needs the specific wording. For
  other returns the consent may sit in the letter.
- AI disclosure: no rule mandates it for CPAs (CNA/AICPA page); the
  firm's policy is a specific disclosure naming the systems used on
  the engagement, the review step and the third parties, following
  ABA Formal Opinion 512's warning against boilerplate.
- Privacy notices by residence (Chapter 53): GDPR Art 13 for EU
  residents, UK GDPR for UK residents.
- Colorado SB 26-189 notice when a covered system is used on the
  client (Chapter 54, broad reading); EU AI Act Art 50(1) is met in the
  systems themselves and is cross-referenced.
"""
from dataclasses import dataclass, field
from typing import List, Set


@dataclass(frozen=True)
class Client:
    key: str
    form: str                  # "1040", "1120", "1065", "1041", ...
    joint: bool = False
    residence: str = "US-IN"   # US-XX, or country code
    pune: bool = True          # pages reviewed in Pune
    systems: frozenset = frozenset({"S01", "S02", "S05"})
    model_provider: bool = True  # model calls carry return data


@dataclass(frozen=True)
class Clause:
    key: str
    text: str
    source: str


CO_COVERED = {"S05", "S09", "S11"}


def is_1040(c: Client) -> bool:
    return c.form.startswith("1040")


def clauses(c: Client) -> List[Clause]:
    out = [Clause("scope", "services, returns and jurisdictions",
                  "Circular 230 s.10.33; Tax Adviser Aug 2026"),
           Clause("responsibilities", "client and firm duties",
                  "Tax Adviser Aug 2026"),
           Clause("ai_use", "systems used on this engagement: "
                  + ", ".join(sorted(c.systems))
                  + "; a professional reviews every output",
                  "firm policy; ABA Op. 512; CNA/AICPA")]
    if c.pune and not is_1040(c):
        out.append(Clause("consent_pune", "consent to disclosure to "
                          "Ashgrove India (Pune), outside the US",
                          "301.7216-3(a)(3)(iii); Rev. Proc. 2013-14"))
    if c.model_provider and not is_1040(c):
        out.append(Clause("consent_model", "consent to disclosure to "
                          "the model provider", "301.7216-3"))
    if c.residence in EU:
        out.append(Clause("gdpr_notice", "privacy notice, GDPR Art 13",
                          "GDPR Art 13; Chapter 53"))
    if c.residence == "GB":
        out.append(Clause("ukgdpr_notice", "privacy notice, UK GDPR",
                          "UK GDPR Art 13; Chapter 53"))
    if c.residence == "US-CO" and c.systems & CO_COVERED:
        out.append(Clause("co_admt", "notice: automated decision-making "
                          "technology used in "
                          + ", ".join(sorted(c.systems & CO_COVERED)),
                          "Colorado 6-1-1704(1)-(2); Chapter 54"))
    if c.joint:
        out.append(Clause("signatures", "both spouses sign",
                          "Tax Adviser Aug 2026"))
    return out


def consents(c: Client) -> List[str]:
    """Separate documents, one per signer, for 1040 information."""
    if not is_1040(c):
        return []
    docs = []
    if c.pune:
        docs.append("7216 consent: disclosure outside the US (Pune)")
    if c.model_provider:
        docs.append("7216 consent: disclosure to model provider")
    signers = 2 if c.joint else 1
    return [f"{d} [signer {i + 1}]" for d in docs
            for i in range(signers)]


EU = {"AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE",
      "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT",
      "RO", "SK", "SI", "ES", "SE"}


def variant(c: Client) -> str:
    """A label for the letter's shape: which optional clauses it has."""
    return "+".join(k.key for k in clauses(c)
                    if k.key not in ("scope", "responsibilities",
                                     "ai_use"))
