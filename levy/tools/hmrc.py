"""HMRC fraud-prevention headers. Required by law for MTD VAT and Income Tax
APIs (S.I. 2019/360 and the Commissioners' directions). The header sets below
are the ones HMRC's guide lists for two connection methods (fetched 16 Nov
2026 IST); check the current guide and HMRC's Test Fraud Prevention Headers
API before relying on them."""
from __future__ import annotations

from typing import Dict, List

REQUIRED = {
    "WEB_APP_VIA_SERVER": [
        "Gov-Client-Connection-Method", "Gov-Client-Browser-JS-User-Agent", "Gov-Client-Device-ID",
        "Gov-Client-Multi-Factor", "Gov-Client-Public-IP", "Gov-Client-Public-IP-Timestamp",
        "Gov-Client-Public-Port", "Gov-Client-Screens", "Gov-Client-Timezone", "Gov-Client-User-IDs",
        "Gov-Client-Window-Size", "Gov-Vendor-Forwarded", "Gov-Vendor-License-IDs",
        "Gov-Vendor-Product-Name", "Gov-Vendor-Public-IP", "Gov-Vendor-Version"],
    "BATCH_PROCESS_DIRECT": [
        "Gov-Client-Connection-Method", "Gov-Client-Device-ID", "Gov-Client-Local-IPs",
        "Gov-Client-Local-IPs-Timestamp", "Gov-Client-MAC-Addresses", "Gov-Client-Timezone",
        "Gov-Client-User-Agent", "Gov-Client-User-IDs", "Gov-Vendor-License-IDs",
        "Gov-Vendor-Product-Name", "Gov-Vendor-Version"],
}


def missing_headers(method: str, headers: Dict[str, str]) -> List[str]:
    if method not in REQUIRED:
        raise ValueError(f"unknown connection method {method}")
    have = {k.lower(): v for k, v in headers.items()}
    out = [h for h in REQUIRED[method] if not have.get(h.lower())]
    if have.get("gov-client-connection-method", method) != method:
        out.append("Gov-Client-Connection-Method does not match the method used")
    return out
