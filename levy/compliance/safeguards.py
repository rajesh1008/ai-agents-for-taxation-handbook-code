"""The FTC Safeguards Rule elements, 16 CFR 314.4 (Chapter 52).

One entry per element a firm must be able to show. 314.6 exempts
institutions with customer information on fewer than 5,000 consumers
from 314.4(b)(1) (written risk assessment), (d)(2) (continuous
monitoring or annual penetration test and six-monthly vulnerability
assessment), (h) (written incident response plan) and (i) (annual
report to the board). Tax preparers are financial institutions under
314.2(h)(2)(viii).
"""
from __future__ import annotations

from typing import Dict, List

ELEMENTS: Dict[str, str] = {
    "a": "Qualified Individual designated",
    "b1": "Written risk assessment",
    "b2": "Periodic risk reassessment",
    "c1": "Access controls, reviewed periodically",
    "c2": "Inventory of data, people, devices, systems",
    "c3": "Encryption in transit and at rest",
    "c4": "Secure development; test external apps",
    "c5": "MFA for any individual accessing a system",
    "c6": "Disposal within two years of last use",
    "c7": "Change management",
    "c8": "Monitor and log authorized users' activity",
    "d1": "Test or monitor key controls",
    "d2": "Continuous monitoring, or annual pen test "
          "and six-monthly vulnerability scans",
    "e": "Security awareness training; qualified staff",
    "f": "Oversee service providers by contract",
    "g": "Evaluate and adjust the program",
    "h": "Written incident response plan",
    "i": "Annual written report to the board",
    "j": "Notify the FTC within 30 days (500 or more)",
}
SMALL_EXEMPT = {"b1", "d2", "h", "i"}


def applicable(consumers: int) -> List[str]:
    if consumers < 5000:
        return [k for k in ELEMENTS if k not in SMALL_EXEMPT]
    return list(ELEMENTS)
