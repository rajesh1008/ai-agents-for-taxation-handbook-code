"""An append-only, hash-chained evidence log (Chapter 50).

Each record carries the SHA-256 of the previous record, so editing,
deleting or reordering any record breaks every link after it. The log
proves the order and content of what was recorded; it proves nothing
about events nobody recorded, and someone who can rewrite the whole
file can rebuild the chain. Anchoring the latest hash somewhere the
firm doesn't control (a ticket, an email to counsel) closes that gap.
"""
import hashlib
import json
from dataclasses import dataclass, field
from typing import List, Optional

GENESIS = "0" * 64


def _h(prev: str, body: dict) -> str:
    raw = prev + json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


@dataclass
class EvidenceLog:
    records: List[dict] = field(default_factory=list)

    @property
    def head(self) -> str:
        return self.records[-1]["hash"] if self.records else GENESIS

    def append(self, at: str, actor: str, kind: str, detail: dict) -> str:
        body = {"seq": len(self.records), "at": at, "actor": actor,
                "kind": kind, "detail": detail}
        h = _h(self.head, body)
        self.records.append({**body, "prev": self.head, "hash": h})
        return h

    def verify(self, anchor: Optional[str] = None) -> Optional[int]:
        """Index of the first bad record, or None if the chain holds
        (and ends at `anchor`, when one is given)."""
        prev = GENESIS
        for k, r in enumerate(self.records):
            body = {x: r[x] for x in ("seq", "at", "actor", "kind",
                                      "detail")}
            if r["prev"] != prev or r["seq"] != k or \
                    _h(prev, body) != r["hash"]:
                return k
            prev = r["hash"]
        if anchor is not None and prev != anchor:
            return len(self.records)
        return None
