"""The evidence pack for one return (Chapter 55).

A pack is an ordered list of Items, each a file with a kind, a time
and a SHA-256. The manifest chains the hashes: each entry's link is
sha256(previous link + item hash + kind + time), so removing,
reordering or editing an item breaks every later link.

verify() checks four things and returns the problems found:
1. every REQUIRED kind is present;
2. every file still hashes to its manifest value;
3. the chain recomputes;
4. ORDER holds: each kind's time is after the kinds it depends on
   (no reviewer sign-off before the engine's computation, no Form 8879
   before sign-off, no e-file before the 8879).
"""
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List

REQUIRED = ["engagement_letter", "consents", "ai_disclosure",
            "source_documents", "computation", "verifier_report",
            "model_log", "review_signoff", "form_8879", "efile_ack"]
ORDER = {"computation": ["source_documents"],
         "verifier_report": ["computation"],
         "review_signoff": ["verifier_report", "computation"],
         "form_8879": ["review_signoff"],
         "efile_ack": ["form_8879"],
         "source_documents": ["engagement_letter", "consents"]}


@dataclass
class Item:
    kind: str
    path: Path
    time: str          # ISO 8601 with offset

    def sha256(self) -> str:
        return hashlib.sha256(self.path.read_bytes()).hexdigest()


def link(prev: str, h: str, kind: str, time: str) -> str:
    return hashlib.sha256((prev + h + kind + time).encode()).hexdigest()


def manifest(items: List[Item]) -> List[Dict]:
    out, prev = [], "0" * 64
    for it in items:
        h = it.sha256()
        prev = link(prev, h, it.kind, it.time)
        out.append({"kind": it.kind, "path": it.path.name,
                    "time": it.time, "sha256": h, "link": prev})
    return out


def verify(items: List[Item], man: List[Dict]) -> List[str]:
    probs = []
    kinds = {it.kind for it in items}
    for k in REQUIRED:
        if k not in kinds:
            probs.append(f"missing: {k}")
    by_path = {m["path"]: m for m in man}
    for it in items:
        m = by_path.get(it.path.name)
        if m is None:
            probs.append(f"not in manifest: {it.path.name}")
        elif it.sha256() != m["sha256"]:
            probs.append(f"hash mismatch: {it.path.name}")
    prev = "0" * 64
    for m in man:
        prev = link(prev, m["sha256"], m["kind"], m["time"])
        if prev != m["link"]:
            probs.append(f"chain broken at: {m['path']}")
            break
    first, last = {}, {}
    for it in items:
        t = datetime.fromisoformat(it.time)
        first[it.kind] = min(first.get(it.kind, t), t)
        last[it.kind] = max(last.get(it.kind, t), t)
    for k, deps in ORDER.items():
        for d in deps:
            if k in first and d in last and first[k] < last[d]:
                probs.append(f"order: {k} before {d}")
    return probs


def write(man: List[Dict], path: Path) -> None:
    path.write_text(json.dumps(man, indent=1))
