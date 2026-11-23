"""Notification clocks for one incident across regimes (Chapter 53).

Each regime has a recipient, a trigger and a deadline measured from
awareness (or discovery, or noticing; the texts differ, and the code
treats all three as the same instant, which the incident record must
justify). Sources: GDPR Art. 33(1) and (2); UK GDPR Art. 33; 16 CFR
314.4(j) (500 or more consumers, 30 days); DPDP Rules 2025 Rule 7
(Board without delay, report within 72 hours), which s.17(1)(d) takes
away for out-of-India data principals; CERT-In Directions 2022 (6
hours); Indiana IC 24-4.9-3-3 (45 days). Processor-to-controller
notice is "without undue delay" in Art. 33(2); contracts usually set
hours, so the clock here uses the contract's figure.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, Iterable, List, Optional

from levy.privacy.regimes import Flow, applicable


@dataclass(frozen=True)
class Clock:
    regime: str
    recipient: str
    due: Optional[datetime]   # None = "without delay", no fixed hour
    note: str
    subjects: int


def clocks(affected: Dict[Flow, int], aware: datetime,
           processor_hours: int = 24) -> List[Clock]:
    by: Dict[tuple, int] = {}
    consumers = 0
    for f, n in affected.items():
        for r in applicable(f):
            key = (r.name, r.role)
            by[key] = by.get(key, 0) + n
            if r.name == "FTC Safeguards":
                consumers += n
    out: List[Clock] = []
    for (name, role), n in sorted(by.items()):
        if name == "CERT-In":
            out.append(Clock(name, "CERT-In", aware + timedelta(hours=6),
                             "6 hours from noticing", n))
        elif name in ("GDPR", "UK GDPR") and role == "controller":
            sa = "ICO" if name == "UK GDPR" else "lead authority"
            out.append(Clock(name, sa, aware + timedelta(hours=72),
                             "Art. 33(1), where feasible; unless "
                             "unlikely to result in a risk", n))
        elif name in ("GDPR", "UK GDPR") and role == "processor":
            out.append(Clock(name, "controller (client)",
                             aware + timedelta(hours=processor_hours),
                             "Art. 33(2) without undue delay; "
                             f"contract {processor_hours}h", n))
        elif name == "DPDP" and role.startswith("s.17"):
            out.append(Clock(name, "none under Rule 7", None,
                             "s.8(6) excluded by s.17(1)(d); "
                             "s.8(5) still applies", n))
        elif name == "DPDP" and role == "processor":
            out.append(Clock(name, "fiduciary (client)",
                             aware + timedelta(hours=processor_hours),
                             "fiduciary owes Rule 7; processor notice "
                             f"by contract {processor_hours}h", n))
        elif name == "DPDP":
            out.append(Clock(name, "Board and each principal", None,
                             "Rule 7: without delay; Board report "
                             "within 72h", n))
            out.append(Clock(name, "Board (detailed report)",
                             aware + timedelta(hours=72),
                             "Rule 7(2)", n))
        elif name == "Indiana breach":
            out.append(Clock(name, "Indiana residents",
                             aware + timedelta(days=45),
                             "IC 24-4.9-3-3: no later than 45 days", n))
    other = {}
    for f, n in affected.items():
        if f.residence.startswith("US-") and f.residence != "US-IN" \
                and f.controller == "ashgrove":
            other[f.residence] = other.get(f.residence, 0) + n
    for st, n in sorted(other.items()):
        out.append(Clock(f"{st} breach law", "not encoded", None,
                         "state statute not modelled; check", n))
    if consumers >= 500:
        out.append(Clock("FTC Safeguards", "FTC",
                         aware + timedelta(days=30),
                         "314.4(j): 500 or more consumers", consumers))
    return sorted(out, key=lambda c: (c.due or aware, c.regime))


@dataclass(frozen=True)
class StateLaw:
    """The fields a state breach statute must supply before it is
    encoded. Only Indiana is filled in; the others stay "not encoded"
    until someone has read the text."""
    state: str
    deadline_days: Optional[int]   # outer limit after discovery
    regulator: str                 # who else must be told, if anyone
    encryption_safe_harbour: Optional[bool]   # None = not yet read
    source: str


STATE_LAWS: Dict[str, StateLaw] = {
    "US-IN": StateLaw("Indiana", 45, "per statute", None,
                      "IC 24-4.9-3-3 (45 days, P.L.171-2022)"),
}
