"""Vendor review against the firm's required terms (Chapter 55).

REQUIRED lists the terms a contract must contain for a vendor that
receives a class of data, with the source of each requirement:

- every vendor with customer information: written safeguards and the
  right to assess them (16 CFR 314.4(f)); breach notice to Ashgrove in
  hours, set so the firm's own clocks can be met (Chapters 50, 53);
- GDPR personal data (EU/UK residents or Northbridge GmbH): the Art
  28(3) terms and a transfer tool if the vendor is outside the EEA;
- return information: no use beyond the service (7216); for a model
  provider, no training on the data and retention no longer than the
  firm's limit;
- AI systems: documentation enough for the firm's Art 26 or Colorado
  duties (instructions, factors, versions).

review() compares a Vendor's terms with what its data classes require
and returns findings, each "missing" or "weak", and a decision:
approve (no findings), conditional (weak only) or hold (any missing).
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

BREACH_HOURS_MAX = 24
RETENTION_DAYS_MAX = 30

REQUIRED = {
    "customer": {"safeguards": "16 CFR 314.4(f)(2)",
                 "assessment": "16 CFR 314.4(f)(3)",
                 "breach_hours": "Ch 50, Ch 53 clocks"},
    "gdpr": {"instructions": "GDPR 28(3)(a)",
             "confidentiality": "GDPR 28(3)(b)",
             "security": "GDPR 28(3)(c)",
             "subprocessors": "GDPR 28(3)(d)",
             "rights_assist": "GDPR 28(3)(e)",
             "deletion": "GDPR 28(3)(g)",
             "audit": "GDPR 28(3)(h)",
             "transfer_tool": "GDPR 44-46"},
    "return_info": {"use_limited": "IRC 7216"},
    "model": {"no_training": "7216; firm policy",
              "retention_days": "firm policy"},
    "ai_system": {"documentation": "AI Act 26; Colorado 6-1-1703"},
}


@dataclass
class Vendor:
    key: str
    name: str
    classes: Set[str]
    terms: Dict[str, object]
    outside_eea: bool = True


@dataclass(frozen=True)
class Finding:
    vendor: str
    term: str
    kind: str          # missing | weak
    source: str
    detail: str = ""


def review(v: Vendor) -> List[Finding]:
    out = []
    for cls in sorted(v.classes):
        for term, src in REQUIRED[cls].items():
            if term == "transfer_tool" and not v.outside_eea:
                continue
            val = v.terms.get(term)
            if val is None or val is False:
                out.append(Finding(v.key, term, "missing", src))
            elif term == "breach_hours" and val > BREACH_HOURS_MAX:
                out.append(Finding(v.key, term, "weak", src,
                                   f"{val}h > {BREACH_HOURS_MAX}h"))
            elif term == "retention_days" and val > RETENTION_DAYS_MAX:
                out.append(Finding(v.key, term, "weak", src,
                                   f"{val}d > {RETENTION_DAYS_MAX}d"))
    return out


def decision(findings: List[Finding]) -> str:
    if any(f.kind == "missing" for f in findings):
        return "hold"
    return "conditional" if findings else "approve"
