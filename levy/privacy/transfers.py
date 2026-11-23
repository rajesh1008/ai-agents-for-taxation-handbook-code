"""Transfer register: every cross-border flow and its mechanism.

Mechanisms recognised: EU to US, the Data Privacy Framework if the
recipient is certified (Implementing Decision (EU) 2023/1795), else
standard contractual clauses (Implementing Decision (EU) 2021/914);
EU to other third countries, SCCs; UK to US, the UK Extension if
certified, else the IDTA or the UK Addendum; UK elsewhere, IDTA or
Addendum; US to India for return information, a 7216 consent naming
offshore disclosure (Chapter 51); India outward, permitted unless the
Central Government restricts the destination under DPDP s.16 (the
list here is empty and must be checked).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Set

from levy.privacy.regimes import EU


@dataclass(frozen=True)
class Transfer:
    flow: str
    origin: str          # "EU", "GB", "US", "IN"
    dest: str
    recipient: str
    mechanism: str = ""  # "DPF", "SCC", "UKExt", "IDTA", "consent"
    return_info: bool = False


RESTRICTED_FROM_IN: Set[str] = set()


def needed(t: Transfer, certified: Set[str]) -> Set[str]:
    if t.origin == "EU" and t.dest != "EU":
        if t.dest == "US" and t.recipient in certified:
            return {"DPF", "SCC"}
        return {"SCC"}
    if t.origin == "GB" and t.dest != "GB":
        if t.dest == "US" and t.recipient in certified:
            return {"UKExt", "IDTA"}
        return {"IDTA"}
    if t.origin == "US" and t.dest != "US" and t.return_info:
        return {"consent"}
    if t.origin == "IN" and t.dest in RESTRICTED_FROM_IN:
        return {"blocked"}
    return set()


def gaps(ts: Iterable[Transfer], certified: Set[str]) -> List[Transfer]:
    out = []
    for t in ts:
        need = needed(t, certified)
        if need and t.mechanism not in need:
            out.append(t)
    return out
