"""Normalise journal data from QBO, Xero and TallyPrime into levy.ledger lines.

These adapters read *exported payloads* (JSON or XML), so they can be tested
offline. Production connectors add OAuth, paging, rate-limit handling and
change tracking; the normalisation contract stays the same.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import date
from typing import Dict, List

from levy.core.money import D
from .model import JournalEntry, Line


def from_qbo_journal(doc: Dict, account_map: Dict[str, str]) -> JournalEntry:
    """QBO JournalEntry object -> JournalEntry. account_map: QBO Account Id -> Levy code."""
    lines = []
    for l in doc["Line"]:
        det = l["JournalEntryLineDetail"]
        code = account_map[det["AccountRef"]["value"]]
        amt = D(str(l["Amount"]))
        if det["PostingType"] == "Debit":
            lines.append(Line(code, debit=amt, memo=l.get("Description", "")))
        else:
            lines.append(Line(code, credit=amt, memo=l.get("Description", "")))
    return JournalEntry(f"qbo-{doc['Id']}", date.fromisoformat(doc["TxnDate"]),
                        doc.get("PrivateNote", ""), lines, source=f"qbo:JournalEntry/{doc['Id']}")


def from_xero_journal(doc: Dict, account_map: Dict[str, str]) -> JournalEntry:
    """Xero Journal (from GET /Journals) -> JournalEntry.

    Xero journal lines carry a signed NetAmount: positive is a debit,
    negative a credit. account_map: Xero AccountCode -> Levy code.
    """
    lines = []
    for jl in doc["JournalLines"]:
        code = account_map[jl["AccountCode"]]
        net = D(str(jl["NetAmount"]))
        lines.append(Line(code, debit=net) if net > 0 else Line(code, credit=-net))
    return JournalEntry(f"xero-{doc['JournalNumber']}", date.fromisoformat(doc["JournalDate"][:10]),
                        doc.get("Reference", ""), lines,
                        source=f"xero:Journal/{doc['JournalID']}")


def from_tally_voucher(xml_text: str, ledger_map: Dict[str, str]) -> List[JournalEntry]:
    """TallyPrime voucher export (XML) -> JournalEntries.

    In Tally exports, ISDEEMEDPOSITIVE=Yes marks the debit side and amounts
    on debit lines are negative. ledger_map: Tally ledger name -> Levy code.
    """
    out = []
    root = ET.fromstring(xml_text)
    for v in root.iter("VOUCHER"):
        d = v.findtext("DATE")
        when = date(int(d[:4]), int(d[4:6]), int(d[6:8]))
        lines = []
        for le in v.iter("ALLLEDGERENTRIES.LIST"):
            name = le.findtext("LEDGERNAME")
            amt = abs(D(le.findtext("AMOUNT")))
            debit = le.findtext("ISDEEMEDPOSITIVE") == "Yes"
            code = ledger_map[name]
            lines.append(Line(code, debit=amt) if debit else Line(code, credit=amt))
        num = v.findtext("VOUCHERNUMBER")
        out.append(JournalEntry(f"tally-{num}", when, v.findtext("NARRATION") or "",
                                lines, source=f"tally:{v.get('VCHTYPE')}/{num}"))
    return out
