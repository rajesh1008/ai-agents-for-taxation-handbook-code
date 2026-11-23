"""Breach-notification clocks for a US tax firm with EU and Indian
clients and a Pune office (Chapter 50).

`obligations(incident)` lists every notice the facts trigger, with the
audience, the deadline (or None where the rule says "immediately" or
"without undue delay" with no fixed period) and the basis. It encodes
the rules as checked on 22 Nov 2026 against the sources in
chapters/ch50_incident_response/sources/sources.txt. It is a
planning aid for counsel, not legal advice: statutes differ on whether
the clock runs from discovery or from a determination that a breach
occurred, on harm thresholds and on exemptions, and this code takes
the earlier reading (discovery) throughout.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional

DAY = timedelta(days=1)
HOUR = timedelta(hours=1)


@dataclass
class Incident:
    discovered: datetime                 # tz-aware
    residents: Dict[str, int]            # "US-IN", "US-TX", ..., "EU", "IND"
    encrypted: bool = False
    key_compromised: bool = False
    tax_preparer: bool = True
    client_tax_data: bool = True         # return data, SSNs
    eu_high_risk: bool = True
    india_entity: bool = True            # Pune office is a body corporate
    residents_notified: Optional[datetime] = None
    ftc_consumers: Optional[int] = None  # customer information is wider
                                         # than state "personal
                                         # information"; default: US total


@dataclass
class Obligation:
    regime: str
    audience: str
    deadline: Optional[datetime]
    rule: str
    source: str
    note: str = ""


@dataclass
class _State:
    code: str
    residents_days: int
    ag: str                    # "any", "threshold", "none"
    ag_threshold: int = 0      # notice if count >= this (inclusive)
    ag_days: Optional[int] = None
    ag_after_resident_notice: bool = False
    cra_over: Optional[int] = None
    src: str = ""
    ag_name: str = "Attorney General"
    extra: Dict[str, str] = field(default_factory=dict)


MINTZ = "Mintz state breach matrix, 22 Jan 2026"
STATES = [
    _State("US-IN", 45, "any", ag_days=45, cra_over=1000,
           src="Ind. Code 24-4.9; " + MINTZ),
    _State("US-TX", 60, "threshold", 250, 30,
           src="Tex. Bus. & Com. Code 521.053; " + MINTZ),
    _State("US-CO", 30, "threshold", 500, 30, cra_over=1000,
           src="C.R.S. 6-1-716; " + MINTZ),
    _State("US-FL", 30, "threshold", 501, 30,
           src="Fla. Stat. 501.171; " + MINTZ,
           ag_name="Department of Legal Affairs"),
    _State("US-WA", 30, "threshold", 501, 30,
           src="RCW 19.255.010; " + MINTZ),
    _State("US-CA", 30, "threshold", 501, 15, ag_after_resident_notice=True,
           src="Cal. Civ. Code 1798.82 as amended by SB 446; " + MINTZ),
]
DPDP_RULE7_IN_FORCE = datetime(2027, 5, 13)


def _safe_harbor(i: Incident) -> bool:
    return i.encrypted and not i.key_compromised


def obligations(i: Incident) -> List[Obligation]:
    d = i.discovered
    out: List[Obligation] = []
    us_total = sum(v for k, v in i.residents.items() if k.startswith("US-"))
    harbor = _safe_harbor(i)
    if i.tax_preparer and i.client_tax_data:
        out.append(Obligation(
            "IRS", "IRS Stakeholder Liaison", None, "immediately",
            "IRS, Data theft information for tax professionals",
            "speed lets the IRS block returns filed with the data"))
        out.append(Obligation(
            "States (tax)", "StateAlert@taxadmin.org", None, "immediately",
            "Federation of Tax Administrators; IRS Pub 5961",
            "company name, FEIN/PTIN, brief description"))
    ftc_n = i.ftc_consumers if i.ftc_consumers is not None else us_total
    if ftc_n >= 500 and not harbor:
        out.append(Obligation(
            "FTC", "Federal Trade Commission", d + 30 * DAY,
            "30 days after discovery (500+ consumers, unencrypted)",
            "16 CFR 314.4(j)"))
    for s in STATES:
        n = i.residents.get(s.code, 0)
        if n == 0 or harbor:
            continue
        due = d + s.residents_days * DAY
        out.append(Obligation(s.code, "affected residents", due,
                              f"{s.residents_days} days", s.src))
        if s.ag == "any" or (s.ag == "threshold" and n >= s.ag_threshold):
            if s.ag_after_resident_notice:
                base = i.residents_notified or due
                ag_due = base + s.ag_days * DAY
                rule = f"{s.ag_days} days after notifying residents"
            else:
                ag_due = d + s.ag_days * DAY
                rule = f"{s.ag_days} days"
            out.append(Obligation(s.code, s.ag_name, ag_due, rule, s.src))
        if s.cra_over is not None and n > s.cra_over:
            out.append(Obligation(s.code, "consumer reporting agencies",
                                  due, "with resident notice", s.src))
    if i.residents.get("EU", 0) and not harbor:
        out.append(Obligation(
            "GDPR", "lead supervisory authority", d + 72 * HOUR,
            "72 hours after becoming aware, where feasible", "GDPR Art. 33"))
        if i.eu_high_risk:
            out.append(Obligation(
                "GDPR", "data subjects", None, "without undue delay",
                "GDPR Art. 34"))
    if i.residents.get("IND", 0) and \
            d.replace(tzinfo=None) >= DPDP_RULE7_IN_FORCE:
        out.append(Obligation(
            "DPDP", "Data Protection Board", None, "without delay",
            "DPDP Rules 2025, rule 7(2)(a)", "initial intimation"))
        out.append(Obligation(
            "DPDP", "Data Protection Board (detailed)", d + 72 * HOUR,
            "72 hours after becoming aware", "DPDP Rules 2025, rule 7(2)(b)"))
        out.append(Obligation(
            "DPDP", "affected Data Principals", None, "without delay",
            "DPDP Rules 2025, rule 7(1)"))
    if i.india_entity:
        out.append(Obligation(
            "CERT-In", "CERT-In", d + 6 * HOUR,
            "6 hours after noticing a reportable incident",
            "CERT-In Directions 20(3)/2022, 28 Apr 2022"))
    return out


def earliest(obls: List[Obligation]) -> List[Obligation]:
    """Obligations in the order they fall due; 'immediately' first."""
    return sorted(obls, key=lambda o: (o.deadline is not None,
                                       o.deadline or datetime.min))
