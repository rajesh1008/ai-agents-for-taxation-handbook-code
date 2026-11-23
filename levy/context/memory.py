"""Per-client memory: isolated by client, stamped by tax year, with provenance and expiry.

What an agent remembers about a client is a fact with a source, and it goes
stale. Each entry records the client, the tax year it describes, where it
came from and when it expires. Recall is always for one client; there is no
query that searches across clients, so one client's facts cannot be pulled
into another's packet by similarity.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional


@dataclass(frozen=True)
class Memory:
    client_id: str
    tax_year: Optional[int]       # None: not year-specific (e.g. date of birth)
    kind: str                     # profile | fact | preference | open_question
    text: str
    source: str
    recorded: date
    expires: Optional[date] = None


class IsolationError(Exception):
    pass


@dataclass
class ClientMemory:
    _by_client: Dict[str, List[Memory]] = field(default_factory=dict)

    def remember(self, m: Memory) -> None:
        if not m.source:
            raise ValueError("a memory needs a source")
        self._by_client.setdefault(m.client_id, []).append(m)

    def recall(self, client_id: str, tax_year: int, today: date) -> List[Memory]:
        out = []
        for m in self._by_client.get(client_id, []):
            if m.client_id != client_id:            # defence in depth
                raise IsolationError("memory filed under the wrong client")
            if m.expires and m.expires < today:
                continue
            if m.tax_year is not None and m.tax_year != tax_year and m.kind == "fact":
                continue                             # last year's facts are not this year's
            out.append(m)
        return out

    def forget(self, client_id: str) -> int:
        """Delete everything for a client (engagement ended, or a deletion request)."""
        return len(self._by_client.pop(client_id, []))

    def expire(self, today: date) -> int:
        n = 0
        for cid, ms in self._by_client.items():
            keep = [m for m in ms if not (m.expires and m.expires < today)]
            n += len(ms) - len(keep)
            self._by_client[cid] = keep
        return n


def leaks(packet_text: str, other_clients: Dict[str, List[str]]) -> List[str]:
    """Identifiers of other clients that appear in a packet (names, SSN tails, addresses)."""
    found = []
    low = packet_text.lower()
    for cid, idents in other_clients.items():
        for ident in idents:
            if ident and ident.lower() in low:
                found.append(f"{cid}: {ident}")
    return found
