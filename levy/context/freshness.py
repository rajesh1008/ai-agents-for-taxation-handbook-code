"""Every section that describes a tax year must describe this one."""
from __future__ import annotations

from typing import List

from .packet import Packet

YEARLESS_OK = {"rulebook", "task", "client_profile", "documents"}


def stale(packet: Packet) -> List[str]:
    out = []
    for s in packet.sections:
        if s.kind == "prior_year":
            if s.tax_year != packet.tax_year - 1:
                out.append(f"{s.title}: prior-year section is for {s.tax_year}, expected {packet.tax_year - 1}")
        elif s.tax_year is None:
            if s.kind not in YEARLESS_OK:
                out.append(f"{s.title}: no tax year stated")
        elif s.tax_year != packet.tax_year:
            out.append(f"{s.title}: describes {s.tax_year}, packet is {packet.tax_year}")
    return out
